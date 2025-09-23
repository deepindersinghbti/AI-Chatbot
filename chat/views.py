from django.shortcuts import render, get_object_or_404
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
import uuid

from .models import (
    UserProfile, ChatSession, ChatMessage, Document, DocumentChunk, Grievance
)
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer, UserSerializer,
    UserProfileSerializer, ChatSessionSerializer, ChatMessageSerializer,
    ChatMessageCreateSerializer, DocumentSerializer, GrievanceSerializer,
    GrievanceCreateSerializer, GrievanceUpdateSerializer
)
from .rag_utils import RAGProcessor, ChatbotEngine
from .email_utils import EmailService


class UserRegistrationView(APIView):
    """User registration view"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    user = serializer.save()

                    # Generate tokens
                    refresh = RefreshToken.for_user(user)

                    return Response({
                        'user': UserSerializer(user).data,
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                        'message': 'User registered successfully'
                    }, status=status.HTTP_201_CREATED)

            except Exception as e:
                return Response({
                    'error': f'Registration failed: {str(e)}'
                }, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLoginView(APIView):
    """User login view"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            try:
                user = User.objects.get(username=serializer.validated_data['username'])

                if not user.check_password(serializer.validated_data['password']):
                    return Response({
                        'error': 'Invalid credentials'
                    }, status=status.HTTP_401_UNAUTHORIZED)

                # Generate tokens
                refresh = RefreshToken.for_user(user)

                return Response({
                    'user': UserSerializer(user).data,
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'message': 'Login successful'
                })

            except User.DoesNotExist:
                return Response({
                    'error': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(APIView):
    """User profile management view"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            serializer = UserProfileSerializer(profile)
            return Response(serializer.data)
        except Exception as e:
            return Response({
                'error': f'Error retrieving profile: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request):
        try:
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            serializer = UserProfileSerializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error updating profile: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ChatSessionViewSet(viewsets.ModelViewSet):
    """Chat session management"""
    serializer_class = ChatSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """Send a message in a chat session"""
        session = self.get_object()
        chatbot_engine = ChatbotEngine()

        try:
            user_message = request.data.get('message', '')
            if not user_message:
                return Response({
                    'error': 'Message content is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Create user message
            user_msg = ChatMessage.objects.create(
                session=session,
                message_type='user',
                content=user_message
            )

            # Process message with chatbot
            result = chatbot_engine.process_chat_message(user_message, str(session.id))

            # Create assistant message
            assistant_msg = ChatMessage.objects.create(
                session=session,
                message_type='assistant',
                content=result['response'],
                metadata={
                    'context_used': result['context_used'],
                    'context_length': result['context_length'],
                    'tokens_used': result['tokens_used'],
                    'context_snippets': result['context_snippets']
                }
            )

            return Response({
                'user_message': ChatMessageSerializer(user_msg).data,
                'assistant_message': ChatMessageSerializer(assistant_msg).data,
                'session': ChatSessionSerializer(session).data
            })

        except Exception as e:
            return Response({
                'error': f'Error processing message: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ChatMessageViewSet(viewsets.ModelViewSet):
    """Chat message management"""
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatMessage.objects.filter(session__user=self.request.user)

    def perform_create(self, serializer):
        # Ensure user can only create messages in their own sessions
        session_id = self.request.data.get('session')
        if session_id:
            try:
                session = ChatSession.objects.get(id=session_id, user=self.request.user)
                serializer.save(session=session)
            except ChatSession.DoesNotExist:
                raise serializers.ValidationError("Invalid session")
        else:
            raise serializers.ValidationError("Session ID is required")


class DocumentViewSet(viewsets.ModelViewSet):
    """Document management for RAG"""
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Document.objects.filter(uploaded_by=self.request.user)

    def perform_create(self, serializer):
        document = serializer.save(uploaded_by=self.request.user)

        # Process document asynchronously (in a real app, use Celery)
        rag_processor = RAGProcessor()
        rag_processor.process_document(document)

    @action(detail=False, methods=['post'])
    def upload_and_process(self, request):
        """Upload and immediately process a document"""
        try:
            title = request.data.get('title', 'Untitled Document')
            content = request.data.get('content', '')

            if not content:
                return Response({
                    'error': 'Document content is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            document = Document.objects.create(
                title=title,
                content=content,
                uploaded_by=request.user
            )

            # Process document
            rag_processor = RAGProcessor()
            success = rag_processor.process_document(document)

            if success:
                return Response({
                    'document': DocumentSerializer(document).data,
                    'message': 'Document uploaded and processed successfully'
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'error': 'Document uploaded but processing failed'
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'error': f'Upload failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def chunks(self, request, pk=None):
        """Get chunks for a document"""
        document = self.get_object()
        chunks = DocumentChunk.objects.filter(document=document)
        return Response({
            'chunks': [{'id': str(chunk.id), 'content': chunk.content, 'index': chunk.chunk_index}
                      for chunk in chunks]
        })

    @action(detail=False, methods=['post'])
    def search(self, request):
        """Search across documents"""
        query = request.data.get('query', '')
        limit = request.data.get('limit', 5)

        if not query:
            return Response({
                'error': 'Query is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            rag_processor = RAGProcessor()
            results = rag_processor.search_similar(query, limit=limit)

            return Response({
                'query': query,
                'results': [{
                    'chunk_id': str(result['chunk'].id),
                    'content': result['chunk'].content,
                    'similarity': result['similarity'],
                    'document': {
                        'id': str(result['document'].id),
                        'title': result['document'].title
                    }
                } for result in results]
            })

        except Exception as e:
            return Response({
                'error': f'Search failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GrievanceViewSet(viewsets.ModelViewSet):
    """Grievance management"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Staff can see all grievances, users can only see their own
        user = self.request.user
        if user.is_staff:
            return Grievance.objects.all()
        return Grievance.objects.filter(user=user)

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return GrievanceCreateSerializer
        return GrievanceSerializer

    def perform_create(self, serializer):
        grievance = serializer.save(
            user=self.request.user,
            status='pending'
        )

        # Send confirmation email
        EmailService.send_grievance_confirmation(grievance)

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """Assign grievance to staff member"""
        grievance = self.get_object()

        if not request.user.is_staff:
            return Response({
                'error': 'Only staff members can assign grievances'
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            assigned_to_id = request.data.get('assigned_to')
            assigned_to = User.objects.get(id=assigned_to_id)

            grievance.assigned_to = assigned_to
            grievance.status = 'in_progress'
            grievance.save()

            # Send notification emails
            EmailService.send_grievance_assigned_notification(grievance)

            return Response({
                'grievance': GrievanceSerializer(grievance).data,
                'message': 'Grievance assigned successfully'
            })

        except User.DoesNotExist:
            return Response({
                'error': 'Assigned user not found'
            }, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve a grievance"""
        grievance = self.get_object()

        if not request.user.is_staff:
            return Response({
                'error': 'Only staff members can resolve grievances'
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            resolution_notes = request.data.get('resolution_notes', '')

            grievance.status = 'resolved'
            grievance.resolution_notes = resolution_notes
            grievance.resolved_at = timezone.now()
            grievance.save()

            # Send resolution notification
            EmailService.send_grievance_resolved_notification(grievance)

            return Response({
                'grievance': GrievanceSerializer(grievance).data,
                'message': 'Grievance resolved successfully'
            })

        except Exception as e:
            return Response({
                'error': f'Error resolving grievance: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        """Rate grievance resolution"""
        grievance = self.get_object()

        if grievance.user != request.user:
            return Response({
                'error': 'Only the grievance owner can rate it'
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            rating = request.data.get('rating')
            if not rating or not (1 <= int(rating) <= 5):
                return Response({
                    'error': 'Rating must be between 1 and 5'
                }, status=status.HTTP_400_BAD_REQUEST)

            grievance.satisfaction_rating = rating
            grievance.save()

            return Response({
                'message': 'Thank you for your feedback!'
            })

        except Exception as e:
            return Response({
                'error': f'Error submitting rating: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chatbot_query(request):
    """Direct chatbot query endpoint"""
    try:
        user_message = request.data.get('message', '')
        if not user_message:
            return Response({
                'error': 'Message is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        chatbot_engine = ChatbotEngine()
        result = chatbot_engine.process_chat_message(user_message)

        return Response({
            'response': result['response'],
            'context_used': result['context_used'],
            'context_snippets': result['context_snippets']
        })

    except Exception as e:
        return Response({
            'error': f'Chatbot error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint"""
    return Response({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'services': {
            'database': 'connected' if Document.objects.exists() else 'empty',
            'openai': 'configured' if hasattr(settings, 'OPENAI_API_KEY') and settings.OPENAI_API_KEY else 'not_configured'
        }
    })
