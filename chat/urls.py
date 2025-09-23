from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router and register viewsets
router = DefaultRouter()
router.register(r'chat/sessions', views.ChatSessionViewSet, basename='chat-session')
router.register(r'chat/messages', views.ChatMessageViewSet, basename='chat-message')
router.register(r'documents', views.DocumentViewSet, basename='document')
router.register(r'grievances', views.GrievanceViewSet, basename='grievance')

urlpatterns = [
    # Include router URLs
    path('', include(router.urls)),

    # Authentication endpoints
    path('auth/register/', views.UserRegistrationView.as_view(), name='user_register'),
    path('auth/login/', views.UserLoginView.as_view(), name='user_login'),
    path('auth/profile/', views.UserProfileView.as_view(), name='user_profile'),

    # Direct chatbot query endpoint
    path('chatbot/query/', views.chatbot_query, name='chatbot_query'),

    # Health check endpoint
    path('health/', views.health_check, name='health_check'),
]
