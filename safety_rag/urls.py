from django.contrib import admin
from django.urls import include, path

# Django 管理后台使用独立前缀，其余页面交给 knowledge 应用处理。
urlpatterns = [path("django-admin/", admin.site.urls), path("", include("knowledge.urls"))]
