"""创建项目配置的 Milvus 集合，不需要先下载或加载 Embedding 模型。"""
from django.conf import settings
from django.core.management.base import BaseCommand
from knowledge.services.vector_store import get_collection


class Command(BaseCommand):
    """按配置创建（或加载已有的）向量集合和 HNSW 索引。"""

    help = "创建 RAG_KU 向量集合和 HNSW 索引"

    def handle(self, *args, **options):
        # 创建表结构只需向量维度，不需要加载数百 MB 的本地模型权重。
        get_collection(settings.EMBEDDING_DIMENSION)
        self.stdout.write(self.style.SUCCESS(
            f"Milvus 集合已就绪：{settings.MILVUS_COLLECTION}（向量维度 {settings.EMBEDDING_DIMENSION}）"
        ))
