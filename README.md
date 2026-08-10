# 工业设备智能知识库 Demo

一个可直接运行的中文 RAG 应用：上传 Markdown/PDF 维修资料，自动切片并写入 ChromaDB；用户描述设备故障后，通过本机 E5 向量模型检索知识，再调用 DeepSeek 等 OpenAI 兼容 API 生成带来源的维修建议和 Markdown 维修报告。

架构细节见 [ARCHITECTURE.md](ARCHITECTURE.md)。

## 功能

- 中文 Streamlit 操作界面
- Markdown/PDF 文本提取、按页追踪和重叠切片
- `intfloat/multilingual-e5-small` 本地中文向量化
- ChromaDB 余弦检索和磁盘持久化
- DeepSeek/OpenAI 兼容 Chat Completions 接口
- 无 API Key 时可使用离线检索模式
- 一键生成并下载 Markdown 维修报告
- FastAPI Swagger 文档和 Docker Compose 部署

## 项目结构

```text
app/
  core/config.py            环境配置
  services/documents.py     文档解析与切片
  services/knowledge_base.py 嵌入与 ChromaDB
  services/llm.py           OpenAI 兼容模型调用
  services/reports.py       报告生成
  api.py                    API 路由
  main.py                   FastAPI 入口
examples/                   两份示例维修资料
scripts/                    示例 PDF 生成与本机启动脚本
streamlit_app.py            中文 Web 界面
docker-compose.yml          API + Web 编排
```

## 本机运行（Windows PowerShell）

要求 Python 3.11 和 [uv](https://docs.astral.sh/uv/)。本机旧项目已缓存 `intfloat/multilingual-e5-small`，默认配置会直接复用 Hugging Face 用户缓存。

```powershell
Copy-Item .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY；不填也可测试离线检索
uv sync --extra dev
```

启动后端：

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

新开一个 PowerShell，启动界面：

```powershell
.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

访问：

- 中文界面：http://localhost:8501
- Swagger API：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/health

首次使用先上传 `examples` 目录的两份文档。首次向量化可能需要数秒；如果本机无模型缓存，SentenceTransformers 会联网下载模型。

## DeepSeek 配置

`.env` 中设置：

```dotenv
OPENAI_API_KEY=你的密钥
OPENAI_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

该项目使用标准 OpenAI Python 客户端，可替换为其他兼容服务的 Base URL 和模型名。密钥只保存在本机 `.env`，该文件已被 Git 忽略。

## Docker Compose

```powershell
Copy-Item .env.example .env
# 填写 .env
docker compose up --build
```

容器首次启动会下载嵌入模型，模型缓存和 ChromaDB 分别存入 `model_cache` 与 `chroma_data` volume。若希望完全离线，可把 `EMBEDDING_MODEL` 指向挂载进容器的模型目录。

停止服务：

```powershell
docker compose down
```

如需同时清空向量库和模型缓存（不可恢复）：

```powershell
docker compose down -v
```

## API 示例

上传文档：

```powershell
curl.exe -X POST http://localhost:8000/api/documents -F "file=@examples/CNC数控车床维修手册.md"
```

故障诊断：

```powershell
$body = @{ fault_description = "主轴运行20分钟后温度报警并伴有异响"; top_k = 4 } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/api/query -Method Post -ContentType "application/json" -Body $body
```

## 测试

```powershell
.venv\Scripts\python.exe -m pytest -q
```

## 安全说明

AI 输出只能作为辅助信息。任何现场维修必须由具备资质的人员执行，并优先遵守原厂手册、企业规程、锁定挂牌和风险评估要求。不得根据模型建议绕过安全联锁或擅自调整安全参数。

