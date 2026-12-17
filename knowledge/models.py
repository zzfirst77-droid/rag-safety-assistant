"""关系型数据库只保存业务元数据；原文分块和向量存放在 Milvus。"""
from django.conf import settings
from django.db import models

class Document(models.Model):
    """保存知识文档的关系型元数据；分块正文和向量单独存在 Milvus。"""

    # 页面用状态区分解析中、可检索和入库失败的文档。
    STATUS_CHOICES = [("processing", "处理中"), ("ready", "已入库"), ("failed", "失败")]
    # 文件名、展示标题和状态由 SQLite 保存，方便文档列表筛选与管理。
    title = models.CharField("文档名称", max_length=200)
    original_name = models.CharField("原始文件名", max_length=255)
    source_type = models.CharField("来源", max_length=20, default="upload")
    chunk_count = models.PositiveIntegerField("分块数", default=0)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="processing")
    error_message = models.TextField("错误说明", blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        # 最新上传的资料显示在文档列表最前面。
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

class ChatLog(models.Model):
    """保存用户问答和来源快照，便于查看历史及后台审计。"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    question = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # 历史问答按最新时间倒序查询。
        ordering = ["-created_at"]
