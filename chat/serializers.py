from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    UserProfile, ChatSession, ChatMessage, Document, DocumentChunk, Grievance
)


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile"""

    class Meta:
        model = UserProfile
        fields = ['phone', 'address', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    profile = UserProfileSerializer(required=False)
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'confirm_password', 'profile']

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords don't match")
        return data

    def create(self, validated_data):
        profile_data = validated_data.pop('profile', {})
        password = validated_data.pop('confirm_password')

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=password
        )

        UserProfile.objects.create(user=user, **profile_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer"""
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile']


class ChatSessionSerializer(serializers.ModelSerializer):
    """Serializer for chat sessions"""
    user = UserSerializer(read_only=True)
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = ['id', 'user', 'title', 'created_at', 'updated_at', 'is_active', 'message_count']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_message_count(self, obj):
        return obj.messages.count()


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serializer for chat messages"""
    session = ChatSessionSerializer(read_only=True)

    class Meta:
        model = ChatMessage
        fields = ['id', 'session', 'message_type', 'content', 'created_at', 'metadata']
        read_only_fields = ['id', 'created_at']


class ChatMessageCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating chat messages"""

    class Meta:
        model = ChatMessage
        fields = ['content', 'message_type', 'metadata']


class DocumentSerializer(serializers.ModelSerializer):
    """Serializer for documents"""
    uploaded_by = UserSerializer(read_only=True)
    chunk_count = serializers.ReadOnlyField()

    class Meta:
        model = Document
        fields = [
            'id', 'title', 'content', 'file_path', 'uploaded_by',
            'uploaded_at', 'is_processed', 'chunk_count'
        ]
        read_only_fields = ['id', 'uploaded_at', 'is_processed', 'chunk_count']


class DocumentChunkSerializer(serializers.ModelSerializer):
    """Serializer for document chunks"""

    class Meta:
        model = DocumentChunk
        fields = ['id', 'document', 'content', 'chunk_index', 'embedding', 'created_at']
        read_only_fields = ['id', 'created_at']


class GrievanceSerializer(serializers.ModelSerializer):
    """Serializer for grievances"""
    user = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)

    class Meta:
        model = Grievance
        fields = [
            'id', 'user', 'subject', 'description', 'category', 'priority',
            'status', 'assigned_to', 'email', 'phone', 'attachments',
            'created_at', 'updated_at', 'resolved_at', 'resolution_notes',
            'satisfaction_rating'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'resolved_at']


class GrievanceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating grievances"""

    class Meta:
        model = Grievance
        fields = [
            'subject', 'description', 'category', 'priority',
            'email', 'phone', 'attachments'
        ]


class GrievanceUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating grievances"""

    class Meta:
        model = Grievance
        fields = [
            'status', 'assigned_to', 'resolution_notes', 'satisfaction_rating'
        ]
