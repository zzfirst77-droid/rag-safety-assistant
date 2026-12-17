#!/usr/bin/env python
"""Django 项目命令入口：迁移数据库、创建管理员、启动服务都从这里执行。"""
import os
import sys

if __name__ == "__main__":
    # 让 Django 管理命令加载本项目配置，再把命令行参数交给 Django。
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "safety_rag.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
