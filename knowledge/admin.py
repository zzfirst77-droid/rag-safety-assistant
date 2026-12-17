from django.contrib import admin
from .models import ChatLog, Document

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """为管理员提供文档状态筛选和标题/文件名搜索。"""
    list_display = ("title", "status", "chunk_count", "uploaded_by", "created_at")
    list_filter = ("status", "source_type")
    search_fields = ("title", "original_name")

@admin.register(ChatLog)
class ChatLogAdmin(admin.ModelAdmin):
    """后台展示问答历史；所有字段设为只读，避免改写审计记录。"""
    list_display = ("user", "question", "created_at")
    readonly_fields = ("user", "question", "answer", "sources", "created_at")
