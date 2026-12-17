"""将仓库内的教学示例规程导入 Milvus，便于第一次启动后立即提问。"""
from pathlib import Path
from uuid import uuid4
from django.core.management.base import BaseCommand, CommandError
from knowledge.models import Document
from knowledge.services.embeddings import get_encoder
from knowledge.services.parser import parse_file
from knowledge.services.vector_store import delete_document_chunks, insert_chunks

class Command(BaseCommand):
    """把仓库内的虚构演示语料可重复地写入 Milvus。"""

    help = "导入 data/demo_safety_rules.md 中的虚构教学示例"

    def handle(self, *args, **options):
        """重建演示文档对应向量，并更新 SQLite 中的分块数量和状态。"""
        path = Path(__file__).resolve().parents[3] / "data" / "demo_safety_rules.md"
        if not path.is_file():
            # 先检查源文件；缺文件时必须在连接 Milvus 或删除旧向量前退出。
            raise CommandError(f"演示语料不存在：{path}。请恢复该文件后重试。")

        # 先完成解析和模型初始化，保证这些步骤失败时现有知识库保持不变。
        pages = parse_file(str(path))
        self.stdout.write("正在加载本地向量模型并批量编码演示语料…")
        encoder = get_encoder()
        title = "安全规程演示资料（虚构教学示例）"

        # 新数据先写入临时文档 ID；确认成功后才删除旧版向量，避免更新失败清空旧数据。
        staging = Document.objects.create(
            title=title,
            original_name=f"{path.name}.staging-{uuid4().hex}",
            source_type="demo",
            status="processing",
        )
        try:
            count = insert_chunks(staging.id, title, pages, encoder)
            if not count:
                raise ValueError("演示语料中没有可入库的文本块。")

            old_documents = Document.objects.filter(original_name=path.name, source_type="demo")
            for old_doc in old_documents:
                delete_document_chunks(old_doc.id)
                old_doc.delete()

            # 新向量确认写入后，临时记录改回稳定文件名并标记可检索。
            staging.original_name = path.name
            staging.chunk_count = count
            staging.status = "ready"
            staging.save(update_fields=["original_name", "chunk_count", "status"])
        except Exception:
            # 清理本次失败的临时数据；原有演示向量在成功写入前不会被动到。
            try:
                delete_document_chunks(staging.id)
            finally:
                staging.delete()
            raise
        self.stdout.write(self.style.SUCCESS(f"演示资料已入库：{count} 个文本块。"))
