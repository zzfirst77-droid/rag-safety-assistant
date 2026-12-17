# 基于 RAG 的安全规程问答助手（Django MVT 学习项目）

这是一个适合本地学习和演示的完整小项目：Django 模板构成前端，Django views/models 构成 MVT 后端，SQLite 保存账号、文档元数据和问答历史；Sentence Transformers 在本机生成中文向量。默认演示模式使用本机 SQLite 向量检索和原文摘录回答，不需要 Docker 或外部大模型服务；也可切换到 Milvus HNSW 检索及 OpenAI 兼容的 Chat Completions API。

项目流程参考了 RAGFlow 一类知识库产品的文档导入、检索和引用回答体验；本项目使用 Django 独立实现，不包含 RAGFlow 源代码。

> `data/demo_safety_rules.md` 是为演示编写的虚构教学资料，不是正式安全规程，不能用于实际作业。部署到真实场景前必须替换为经过授权、审核、版本管理的有效规程，并完成安全评测。

## 1. 环境准备

- Python 3.10 或更新版本
- Docker Desktop（仅在选择 Milvus 模式时需要）
- 如本机尚未缓存 Embedding 模型，首次运行需要联网下载模型

在项目目录执行：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python main.py --demo
```

Linux/macOS 激活虚拟环境的命令是 `source .venv/bin/activate`。

## 2. 初始化与账号

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py load_demo
python manage.py runserver
```

### 一键运行演示（Windows）

双击项目目录中的 `一键启动演示.bat`。首次运行会检查依赖、创建本地数据库、导入内置演示资料并启动网站；首次加载本地 Embedding 模型可能需要几分钟。默认使用 SQLite 保存向量，不需要启动 Docker 或配置大模型 API。

- 打开 <http://127.0.0.1:8000/>
- 演示管理员账号：`demo`
- 演示密码：`Demo12345!`
- 管理员登录后可在“知识文档”页上传自己的 PDF、DOCX、Markdown 或 TXT 文件
- 内置资料是虚构的教学示例，仅供功能演示

运行中的终端窗口不要关闭；按 `Ctrl+C` 停止服务。若浏览器无法打开，先检查启动窗口是否仍在运行。

打开 <http://127.0.0.1:8000/> 登录。`createsuperuser` 创建的账号是管理员，可以上传和删除知识文档；登录页提供的自助注册只会创建普通用户。管理员也可在 Django 后台管理账号和记录。

默认使用中文向量模型 `BAAI/bge-small-zh-v1.5`，首次使用时下载到本地缓存，随后使用本地 CPU 计算 Embedding。若模型已预先下载，可以在 `.env` 中将 `EMBEDDING_MODEL` 配置成本地模型目录。该模型输出 512 维向量，需与 Milvus 集合维度保持一致。

可选地在 `.env` 设置 `HF_TOKEN` 以提高 Hugging Face 下载限额；模型下载完成后，后续入库可直接使用本地缓存。

### 配置大模型 API

在 `.env` 中填写 API 服务商提供的兼容地址、密钥和模型名。密钥只由 Django 服务端读取，不会发送到浏览器：

```dotenv
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=替换为你的API密钥
LLM_MODEL=gpt-4o-mini
LLM_TIMEOUT=60
```

其他兼容 OpenAI Chat Completions 的服务也可使用；按服务商文档替换 `LLM_API_BASE`、`LLM_MODEL` 和密钥。保存后重启服务。聊天页会显示是否已启用 API；未配置时展示检索到的原文。API 调用失败会在页面显示错误，检查服务商地址、模型权限、余额和网络连接。

演示知识库包含约 200 条虚构的安全教学条目。修改或首次导入后，在项目目录运行 `python manage.py load_demo` 更新并写入 Milvus；重复运行只重建这份演示资料的向量，不会删除其他文档。

默认 `VECTOR_STORE=sqlite`，适合单机演示。若要使用 Milvus，先启动 Docker Compose，再将 `.env` 中的 `VECTOR_STORE` 设为 `milvus`。Milvus 集合名只允许字母、数字和下划线，不能直接使用中文名。运行 `python manage.py create_vector_collection` 可先建集合和 HNSW 索引；切换 Embedding 维度时运行 `python manage.py rebuild_vector_collection` 重建空集合，命令会拒绝删除非空集合，除非显式加 `--force`。随后运行 `python manage.py load_demo` 导入演示语料。当前默认中文 BGE 模型输出 512 维向量。

### 导入真实企业制度

项目整理了一份真实企业岗位作业手册的官方来源和导入步骤，见 [data/official_company_policy_source.md](data/official_company_policy_source.md)。该文件来自国家矿山安全监察局官网公布的通知附件，原件为国能神东煤炭集团《岗位标准作业流程执行手册（综采）》。请从该官方页面下载原始 PDF，再通过管理员“知识文档”页面上传；系统按 PDF 页提取文本并保留原页码。来源文件适用范围有限，使用前须核验本单位制度和版本。

## 3. 项目目录

```text
safety_rag/                 Django 设置与入口
knowledge/models.py         文档元数据、问答历史（SQLite）
knowledge/views.py          MVT 控制器和 JSON 接口
knowledge/services/parser.py 文档解析、重叠分块
knowledge/services/embeddings.py 本地向量模型
knowledge/services/vector_store.py Milvus 集合、HNSW、写入和检索
knowledge/services/rag.py   召回、低分拒答、来源整理
templates/knowledge/        登录、注册、对话、文档管理页面
static/                     页面样式和浏览器交互
data/demo_safety_rules.md   200 条虚构安全教学示例
data/official_company_policy_source.md 真实企业制度来源与导入说明
```

## 4. API 快速试用

- `GET /health/` 服务健康检查
- `POST /api/ask/` 登录后提问，JSON 请求体：`{"question":"入井前需要检查什么？"}`。Django 会校验登录和 CSRF。
- `POST /api/documents/` 管理员上传 `file` multipart 文件
- `POST /api/documents/<id>/delete/` 管理员删除文档及向量库中的分块

可以在浏览器的知识文档页上传 TXT、Markdown、PDF 或 DOCX。PDF 会尽力提取文本并保留页码；扫描件 OCR 不在本学习版范围内。DOCX 用段落序号作为来源定位。

## 5. 重要实现说明

1. **MVT**：`models.py` 管数据，`views.py` 接收请求和组织业务，`templates/` 渲染页面。`/api/` 路由为页面交互提供 JSON 响应。
2. **检索**：文档按页面/段落解析，约 500 字符切块并保留 80 字符重叠；默认向量存本地 SQLite，也可切换到 Milvus，召回结果附文档标题、页码/段落号和相似度。
3. **拒答**：最高 Cosine 分数低于 `.env` 的 `RAG_MIN_SCORE` 时不请求生成 API，直接说明知识库缺少可靠依据。阈值只是演示参数，应使用真实问答集校准。
4. **生成与引用**：API 提示词要求模型仅依据召回证据作答，并在句末标注资料编号；页面同时列出原文标题、条目号和相似度，便于核对。低相关度拒答不能替代正式安全审核。
5. **生产化边界**：当前可本地运行并演示核心链路，但尚未实现后台任务队列、文件杀毒/OCR、审计留存、租户隔离、生产级监控和部署编排。真实上线还需配置强密钥、HTTPS、数据库备份、Milvus 认证/持久化策略、日志与权限审查，并用授权规程和评测集验证。

停止 Milvus：`docker compose down`。保留本地向量数据；若要删除 Milvus 数据卷，需显式运行 `docker compose down -v`（该操作会清空向量库）。
