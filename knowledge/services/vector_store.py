"""Milvus 访问层：负责集合、HNSW 索引、批量写入和向量召回。"""
import json
import math
import os
import sqlite3
import uuid
from django.conf import settings
from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections, utility

def _sqlite_connection():
    path = settings.VECTOR_DB_PATH
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("""CREATE TABLE IF NOT EXISTS vector_chunks (
        id TEXT PRIMARY KEY, document_id INTEGER NOT NULL, title TEXT NOT NULL,
        page INTEGER NOT NULL, chunk TEXT NOT NULL, embedding TEXT NOT NULL
    )""")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_vector_chunks_document ON vector_chunks(document_id)")
    return connection

def _cosine(left, right):
    denominator = math.sqrt(sum(x * x for x in left) * sum(y * y for y in right))
    return sum(x * y for x, y in zip(left, right)) / denominator if denominator else 0.0

def connect():
    """使用项目配置连接本地或远程 Milvus 服务。"""
    connections.connect(alias="default", uri=settings.MILVUS_URI, token=settings.MILVUS_TOKEN or None)

def get_collection(vector_dimension: int):
    """创建缺失的向量集合和 HNSW 索引，并加载集合供读写使用。"""
    connect()
    name = settings.MILVUS_COLLECTION
    if not utility.has_collection(name):
        # 文本元数据与 embedding 一起写入，检索命中后可直接生成引用。
        fields = [
            FieldSchema("id", DataType.VARCHAR, is_primary=True, max_length=64),
            FieldSchema("document_id", DataType.INT64),
            FieldSchema("title", DataType.VARCHAR, max_length=512),
            FieldSchema("page", DataType.INT64),
            FieldSchema("chunk", DataType.VARCHAR, max_length=8192),
            FieldSchema("embedding", DataType.FLOAT_VECTOR, dim=vector_dimension),
        ]
        schema = CollectionSchema(fields, description="安全规程问答知识片段")
        collection = Collection(name, schema)
        collection.create_index("embedding", {"index_type": "HNSW", "metric_type": "COSINE", "params": {"M": 16, "efConstruction": 200}})
    collection = Collection(name)
    collection.load()
    return collection

def insert_chunks(document_id: int, title: str, pages, encoder):
    """逐页切分并向量化文档，再按 Milvus 列式格式批量写入。"""
    # 先整理所有分块，再统一批量编码；逐条调用模型会让大文档入库过慢。
    chunks = []
    for page_number, text in pages:
        for chunk in encoder.split(text):
            chunks.append((str(uuid.uuid4()), document_id, title[:512], page_number, chunk))
    if chunks:
        vectors = encoder.embed_many([row[4] for row in chunks])
        rows = [(*chunk, vector) for chunk, vector in zip(chunks, vectors)]
        if settings.VECTOR_STORE == "sqlite":
            with _sqlite_connection() as connection:
                connection.executemany(
                    "INSERT INTO vector_chunks(id, document_id, title, page, chunk, embedding) VALUES (?, ?, ?, ?, ?, ?)",
                    [(row[0], row[1], row[2], row[3], row[4], json.dumps(row[5])) for row in rows],
                )
            return len(rows)
        collection = get_collection(encoder.dimension)
        # PyMilvus 接受按字段排列的列式数据。
        collection.insert([[row[index] for row in rows] for index in range(6)])
        collection.flush()
    return len(rows)

def search(question: str, encoder, top_k: int):
    """将问题向量化，按 Cosine 相似度返回最相关文本块和出处。"""
    if settings.VECTOR_STORE == "sqlite":
        query = encoder.embed_one(question)
        with _sqlite_connection() as connection:
            rows = connection.execute("SELECT document_id, title, page, chunk, embedding FROM vector_chunks").fetchall()
        matches = [{"document_id": row[0], "title": row[1], "page": row[2], "text": row[3],
                    "score": _cosine(query, json.loads(row[4]))} for row in rows]
        return sorted(matches, key=lambda item: item["score"], reverse=True)[:top_k]
    collection = get_collection(encoder.dimension)
    results = collection.search(
        data=[encoder.embed_one(question)], anns_field="embedding", limit=top_k,
        # PyMilvus 2.6 使用 param 参数传入 ANN 检索配置。
        param={"metric_type": "COSINE", "params": {"ef": 64}},
        output_fields=["document_id", "title", "page", "chunk"],
    )
    return [{"document_id": hit.entity.get("document_id"), "title": hit.entity.get("title"),
             "page": hit.entity.get("page"), "text": hit.entity.get("chunk"), "score": float(hit.score)}
            for hit in results[0]]

def delete_document_chunks(document_id: int):
    """只删除指定文档 ID 的向量，保留其他知识文档。"""
    if settings.VECTOR_STORE == "sqlite":
        with _sqlite_connection() as connection:
            connection.execute("DELETE FROM vector_chunks WHERE document_id = ?", (int(document_id),))
        return
    connect()
    if utility.has_collection(settings.MILVUS_COLLECTION):
        Collection(settings.MILVUS_COLLECTION).delete(f"document_id == {int(document_id)}")
