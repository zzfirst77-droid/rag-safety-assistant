"""模型只加载一次；SentenceTransformer 首次运行会下载模型到本机缓存。"""
from functools import lru_cache
from pathlib import Path
from django.conf import settings

@lru_cache(maxsize=1)
def get_encoder():
    """延迟加载并缓存一个模型实例，避免每个请求重复初始化模型。"""
    from sentence_transformers import SentenceTransformer
    model_name = settings.EMBEDDING_MODEL
    local_files_only = False
    if settings.DEMO_MODE:
        if Path(model_name).is_dir():
            local_files_only = True
        else:
            # 已有缓存时离线直接启动；新机器没有缓存时仍允许首次下载模型。
            from huggingface_hub import snapshot_download
            try:
                model_name = snapshot_download(model_name, local_files_only=True)
                local_files_only = True
            except Exception:
                pass
    return LocalEncoder(SentenceTransformer(
        model_name,
        device=settings.EMBEDDING_DEVICE,
        local_files_only=local_files_only,
    ))

class LocalEncoder:
    """统一单条向量编码和文本切分接口，供入库与问答复用。"""

    def __init__(self, model):
        # 记录向量维度，创建 Milvus 集合时必须使用相同维度。
        self.model = model
        # Sentence Transformers 新版更名为 get_embedding_dimension，旧版保留兼容方法。
        get_dimension = getattr(model, "get_embedding_dimension", None) or model.get_sentence_embedding_dimension
        self.dimension = get_dimension()

    def embed_one(self, text):
        """生成单条查询向量，并应用模型专用的查询前缀（如 BGE 指令）。"""
        query_text = f"{settings.EMBEDDING_QUERY_PREFIX}{text}"
        return self.model.encode(query_text, normalize_embeddings=True).tolist()

    def embed_many(self, texts, batch_size=32):
        """批量编码文档分块，减少逐条调用模型的固定开销。"""
        if not texts:
            return []
        vectors = self.model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def split(self, text):
        """延迟导入切分函数，避免模型与文档解析模块互相依赖。"""
        from .parser import split_text
        return split_text(text)
