"""准备本地演示账号和内置知识资料。"""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "创建本地演示管理员并导入演示安全资料"

    def handle(self, *args, **options):
        user_model = get_user_model()
        user, created = user_model.objects.get_or_create(
            username="demo",
            defaults={"is_staff": True, "is_superuser": True, "is_active": True},
        )
        user.is_staff = True
        user.is_superuser = True
        user.set_password("Demo12345!")
        user.save(update_fields=["is_staff", "is_superuser", "password"])
        self.stdout.write(self.style.SUCCESS("演示管理员已准备：demo / Demo12345!"))
        call_command("load_demo")
