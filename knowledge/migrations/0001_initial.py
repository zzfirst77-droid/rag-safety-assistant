"""初始数据库结构：文档元数据表和用户问答历史表。"""
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Document", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=200, verbose_name="文档名称")),
            ("original_name", models.CharField(max_length=255, verbose_name="原始文件名")),
            ("source_type", models.CharField(default="upload", max_length=20, verbose_name="来源")),
            ("chunk_count", models.PositiveIntegerField(default=0, verbose_name="分块数")),
            ("status", models.CharField(choices=[("processing", "处理中"), ("ready", "已入库"), ("failed", "失败")], default="processing", max_length=20, verbose_name="状态")),
            ("error_message", models.TextField(blank=True, verbose_name="错误说明")),
            ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
            ("uploaded_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
        migrations.CreateModel(name="ChatLog", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("question", models.TextField()), ("answer", models.TextField()), ("sources", models.JSONField(default=list)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
    ]
