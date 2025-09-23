"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

def api_root(request):
    """
    Welcome page showing available API endpoints
    """
    return JsonResponse({
        "message": "Welcome to the Chatbot API",
        "version": "1.0.0",
        "endpoints": {
            "admin": "/admin/",
            "api": {
                "base": "/api/",
                "authentication": {
                    "token": "/api/token/",
                    "token_refresh": "/api/token/refresh/"
                },
                "chat": {
                    "sessions": "/api/chat/sessions/",
                    "messages": "/api/chat/messages/",
                    "chatbot_query": "/api/chatbot/query/"
                },
                "user_management": {
                    "register": "/api/auth/register/",
                    "login": "/api/auth/login/",
                    "profile": "/api/auth/profile/"
                },
                "documents": "/api/documents/",
                "grievances": "/api/grievances/",
                "health_check": "/api/health/"
            }
        },
        "documentation": "Use the /api/ endpoints for chatbot functionality",
        "status": "Server is running successfully!"
    })

urlpatterns = [
    path('', api_root, name='api_root'),  # Root URL
    path('admin/', admin.site.urls),
    path('api/', include('chat.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
