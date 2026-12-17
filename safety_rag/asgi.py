import os
from django.core.asgi import get_asgi_application
# ASGI 入口供支持异步协议的 Web 服务器加载 Django 应用。
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "safety_rag.settings")
application = get_asgi_application()
