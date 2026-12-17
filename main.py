"""一键启动 Django 项目。

用法：python main.py
可选：python main.py --host 0.0.0.0 --port 8000
若不想启动时自动执行数据库迁移：python main.py --no-migrate
"""
import argparse
import os
import sys


def main():
    # 确保从任意当前目录运行时，也能找到项目设置和 .env 文件。
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)
    sys.path.insert(0, project_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "safety_rag.settings")

    parser = argparse.ArgumentParser(description="启动安全规程问答助手")
    parser.add_argument("--host", default="127.0.0.1", help="Web 服务监听地址，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=8000, help="Web 服务端口，默认 8000")
    parser.add_argument("--no-migrate", action="store_true", help="跳过启动前的数据库迁移")
    parser.add_argument("--demo", action="store_true", help="启动前导入内置演示资料并创建演示账号")
    args = parser.parse_args()

    import django

    django.setup()

    from django.core.management import call_command

    if not args.no_migrate:
        print("正在检查并更新本地数据库…")
        call_command("migrate", interactive=False)

    if args.demo:
        call_command("setup_demo")

    print(f"安全规程问答助手启动中：http://{args.host}:{args.port}/")
    print("按 Ctrl+C 停止服务。")
    # 关闭自动重载，避免一键启动脚本在 Windows 上遗留父进程或启动后没有监听端口。
    call_command("runserver", f"{args.host}:{args.port}", "--noreload")


if __name__ == "__main__":
    main()
