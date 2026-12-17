"""MVT 控制器层：处理登录、权限校验、页面渲染与 JSON API。"""
import json
import os
from functools import wraps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from .models import ChatLog, Document
from .services.parser import parse_file
from .services.rag import answer_question
from .services.vector_store import delete_document_chunks, insert_chunks

def admin_required(view_func):
    """要求用户已登录且具备管理员身份，再执行文档管理操作。"""
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            return JsonResponse({"error": "此操作仅管理员可用。"}, status=403)
        return view_func(request, *args, **kwargs)
    return wrapped

def home(request):
    """按登录状态把访问者带到问答页或登录页。"""
    return redirect("chat" if request.user.is_authenticated else "login")

def register(request):
    """创建普通用户账号并自动登录，不开放管理员权限字段。"""
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()  # 新注册账号默认是普通用户，只有管理员可管理资料。
            login(request, user)
            return redirect("chat")
    else:
        form = UserCreationForm()
    return render(request, "knowledge/register.html", {"form": form})

@login_required
def chat_page(request):
    """渲染问答界面和当前用户最近的历史记录。"""
    logs = ChatLog.objects.filter(user=request.user)[:12]
    # 只向页面传递“是否已配置”的布尔值，API 密钥始终留在服务端。
    return render(request, "knowledge/chat.html", {"logs": logs, "llm_api_enabled": bool(settings.LLM_API_KEY)})

@login_required
@require_POST
def ask_api(request):
    """校验问题，执行 RAG 问答，并保存答案和引用来源。"""
    try:
        # JSON 只接受非空且有限长度的问题，避免异常大请求进入检索链路。
        data = json.loads(request.body or "{}")
        question = str(data.get("question", "")).strip()
        if not question or len(question) > 1000:
            return JsonResponse({"error": "问题不能为空，且最多 1000 个字符。"}, status=400)
        answer, sources = answer_question(question)
        ChatLog.objects.create(user=request.user, question=question, answer=answer, sources=sources)
        return JsonResponse({"answer": answer, "sources": sources})
    except Exception as exc:
        # 真实部署请将详细异常写入服务端日志，避免把内部信息暴露给浏览器。
        return JsonResponse({"error": f"问答暂不可用，请检查 Milvus 和本地 Embedding 模型。({type(exc).__name__})"}, status=503)

@login_required
def documents_page(request):
    """管理员可查看全部文档，普通用户只能看到处理成功的文档。"""
    return render(request, "knowledge/documents.html", {
        "documents": Document.objects.all() if request.user.is_staff else Document.objects.filter(status="ready")
    })

@admin_required
@require_POST
def upload_document(request):
    """接收管理员上传的文件，解析、切分、向量化并写入 Milvus。"""
    uploaded = request.FILES.get("file")
    if not uploaded:
        return JsonResponse({"error": "请选择一个文件。"}, status=400)
    allowed = {".txt", ".md", ".pdf", ".docx"}
    suffix = os.path.splitext(uploaded.name)[1].lower()
    if suffix not in allowed:
        return JsonResponse({"error": "仅支持 TXT、Markdown、PDF、DOCX。"}, status=400)
    if uploaded.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
        return JsonResponse({"error": f"文件不能超过 {settings.MAX_UPLOAD_MB} MB。"}, status=400)
    # 先创建处理中记录，使页面和异常处理都能关联到同一份文档。
    doc = Document.objects.create(title=os.path.basename(uploaded.name), original_name=os.path.basename(uploaded.name), uploaded_by=request.user)
    os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
    stored_path = os.path.join(settings.MEDIA_ROOT, f"document_{doc.id}{suffix}")
    try:
        with open(stored_path, "wb") as target:
            for block in uploaded.chunks():
                target.write(block)
        # parser 保留 PDF 页码；embedding 与向量写入只在文件落盘后开始。
        pages = parse_file(stored_path)
        from .services.embeddings import get_encoder
        doc.chunk_count = insert_chunks(doc.id, doc.title, pages, get_encoder())
        if not doc.chunk_count:
            raise ValueError("文件中没有提取到可用文本。")
        doc.status = "ready"
        doc.save(update_fields=["chunk_count", "status"])
        return JsonResponse({"id": doc.id, "title": doc.title, "chunks": doc.chunk_count})
    except Exception as exc:
        doc.status, doc.error_message = "failed", str(exc)[:1000]
        doc.save(update_fields=["status", "error_message"])
        if os.path.exists(stored_path):
            os.remove(stored_path)
        return JsonResponse({"error": f"入库失败：{type(exc).__name__}，请确认 Milvus 已启动且模型可用。"}, status=503)

@admin_required
@require_POST
def delete_document(request, document_id):
    """删除文档前先清理其向量，防止搜索返回已删除资料。"""
    doc = get_object_or_404(Document, id=document_id)
    try:
        delete_document_chunks(doc.id)
    except Exception as exc:
        return JsonResponse({"error": f"Milvus 删除失败：{type(exc).__name__}"}, status=503)
    doc.delete()
    return JsonResponse({"ok": True})

@require_GET
def health(request):
    """提供轻量服务状态接口，不代表 Milvus 或外部 API 已完成连通性检查。"""
    return JsonResponse({"status": "ok", "service": "safety-rag", "milvus_uri": settings.MILVUS_URI})
