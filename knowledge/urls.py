from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

# 页面路由和 JSON API 路由集中登记；命名路由供模板反向解析。
urlpatterns = [
    path("", views.home, name="home"),
    path("login/", auth_views.LoginView.as_view(template_name="knowledge/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("chat/", views.chat_page, name="chat"),
    path("api/ask/", views.ask_api, name="ask_api"),
    path("documents/", views.documents_page, name="documents"),
    path("api/documents/", views.upload_document, name="upload_document"),
    path("api/documents/<int:document_id>/delete/", views.delete_document, name="delete_document"),
    path("health/", views.health, name="health"),
]
