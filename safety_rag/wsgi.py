import os
from django.core.wsgi import get_wsgi_application
# WSGI 入口供同步 Web 服务器部署时加载 Django 应用。
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "safety_rag.settings")
application = get_wsgi_application()
