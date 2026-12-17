"""开发友好的 Django 配置。部署时请通过环境变量设置密钥和允许访问的域名。"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# 从项目根目录读取本地环境变量文件；部署环境变量优先于文件默认值。
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "local-learning-key-change-before-deploy")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")]

# Django 内置认证、会话、模板和静态文件应用，加上本项目 knowledge 应用。
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "knowledge",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
# Django 按此模块解析 URL，并使用模板配置渲染页面。
ROOT_URLCONF = "safety_rag.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "safety_rag.wsgi.application"
ASGI_APPLICATION = "safety_rag.asgi.application"
# 用户、文档元数据及聊天记录保存在 SQLite；向量内容单独保存在 Milvus。
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
# 本地化启用，数据库时间统一以带时区的时间戳保存。
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# 上传文件保存在 media 目录；当前实现处理完后不会把原文件提供为公开 URL。
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "chat"
LOGOUT_REDIRECT_URL = "login"

# 向量库连接配置；URI 指向 Milvus，token 为空时按本地无认证实例连接。
MILVUS_URI = os.getenv("MILVUS_URI", "http://127.0.0.1:19530")
MILVUS_TOKEN = os.getenv("MILVUS_TOKEN", "")
# Milvus 资源名仅支持字母、数字和下划线；RAG_KU 对应用户要求的“RAG库”。
MILVUS_COLLECTION = os.getenv("MILVUS_COLLECTION", "RAG_KU")
# SQLite 模式适合单机演示，不需要启动 Docker 或独立向量数据库。
VECTOR_STORE = os.getenv("VECTOR_STORE", "sqlite").strip().lower()
VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH", str(BASE_DIR / "data" / "vectors.sqlite3"))
# 本地 Embedding 模型用于问题和文档向量化，设备默认使用 CPU。
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")
# 默认多语言模型输出 384 维向量；更换模型时需同步调整此值。
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "512"))
# BGE 中文检索模型建议给查询文本加指令前缀；可在 .env 中覆盖或置空。
_default_query_prefix = "为这个句子生成表示以用于检索相关文章：" if "bge-small-zh" in EMBEDDING_MODEL.lower() else ""
EMBEDDING_QUERY_PREFIX = os.getenv("EMBEDDING_QUERY_PREFIX", _default_query_prefix)
# Top-K 控制召回数量，最低分数用于在调用生成 API 前拦截低相关问题。
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))
RAG_MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.25"))
# 大模型地址兼容 OpenAI Chat Completions；密钥仅由后端读取，不能传到前端。
LLM_API_BASE = os.getenv("LLM_API_BASE", "https://api.openai.com/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "60"))
# 演示模式默认只展示检索原文，避免启动后向外部 API 发送请求。
DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_MB * 1024 * 1024
