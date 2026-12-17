"""按当前 Embedding 模型维度安全重建 Milvus 集合和 HNSW 索引。"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from pymilvus import Collection, connections, utility
from knowledge.services.vector_store import get_collection


class Command(BaseCommand):
    """重建配置中的集合；默认拒绝删除含有向量的集合。"""

    help = "按 EMBEDDING_DIMENSION 重建 Milvus 向量集合"

    def add_arguments(self, parser):
        # --force 仅在用户明确接受清空当前集合向量时使用。
        parser.add_argument("--force", action="store_true", help="即使集合有数据也先删除再重建")

    def handle(self, *args, **options):
        # 先连到服务并核对实体数，避免重建时无意丢失现有文档向量。
        connections.connect(
            alias="default",
            uri=settings.MILVUS_URI,
            token=settings.MILVUS_TOKEN or None,
        )
        name = settings.MILVUS_COLLECTION
        if utility.has_collection(name):
            existing = Collection(name)
            count = existing.num_entities
            if count and not options["force"]:
                raise CommandError(
                    f"集合 {name} 当前有 {count} 条向量。确认可清空后再加 --force 重建。"
                )
            utility.drop_collection(name)

        # get_collection 会按给定维度创建字段、HNSW 索引并加载集合。
        get_collection(settings.EMBEDDING_DIMENSION)
        self.stdout.write(self.style.SUCCESS(
            f"集合已重建：{name}（{settings.EMBEDDING_DIMENSION} 维，HNSW/COSINE）"
        ))
