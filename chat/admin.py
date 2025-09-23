from django.contrib import admin
from .models import UserProfile, ChatSession, ChatMessage, Document, DocumentChunk, Grievance


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'created_at', 'updated_at']
    search_fields = ['user__username', 'user__email', 'phone']
    list_filter = ['created_at', 'updated_at']


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'title', 'created_at', 'updated_at', 'is_active', 'message_count']
    search_fields = ['user__username', 'title']
    list_filter = ['created_at', 'updated_at', 'is_active']
    readonly_fields = ['id', 'created_at', 'updated_at']

    def message_count(self, obj):
        return obj.messages.count()
    message_count.short_description = 'Messages'


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'message_type', 'created_at', 'content_preview']
    search_fields = ['session__user__username', 'content']
    list_filter = ['message_type', 'created_at', 'session__user']
    readonly_fields = ['id', 'created_at']

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content Preview'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'uploaded_by', 'uploaded_at', 'is_processed', 'chunk_count']
    search_fields = ['title', 'uploaded_by__username']
    list_filter = ['uploaded_at', 'is_processed']
    readonly_fields = ['id', 'uploaded_at', 'is_processed', 'chunk_count']


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ['id', 'document', 'chunk_index', 'content_preview']
    search_fields = ['document__title', 'content']
    list_filter = ['document', 'chunk_index']
    readonly_fields = ['id', 'created_at']

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content Preview'


@admin.register(Grievance)
class GrievanceAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'subject', 'status', 'priority', 'created_at', 'assigned_to']
    search_fields = ['user__username', 'subject', 'description']
    list_filter = ['status', 'priority', 'created_at', 'category']
    readonly_fields = ['id', 'created_at', 'updated_at', 'resolved_at']
    # filter_horizontal = ['attachments']  # Only for many-to-many fields

    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'subject', 'description', 'category', 'priority')
        }),
        ('Contact Information', {
            'fields': ('email', 'phone')
        }),
        ('Status & Assignment', {
            'fields': ('status', 'assigned_to')
        }),
        ('Resolution', {
            'fields': ('resolution_notes', 'satisfaction_rating'),
            'classes': ('collapse',)
        }),
        ('Attachments', {
            'fields': ('attachments',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'resolved_at'),
            'classes': ('collapse',)
        })
    )
