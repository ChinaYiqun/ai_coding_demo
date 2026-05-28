# AI Coding Navigator — MVP 实现

参考文档：`../docs/ai-coding-mvp/`、`../ai_coding_mvp_product_doc.md`。

## 总览

```
app/
├── backend/    FastAPI 服务，提供想法解析 / 搜索 / 评分 / 报告 / 决策 / 需求完善 / Docker 部署 / AI 协作导出
├── frontend/   Next.js 14 (App Router + TS + Tailwind) 6 个核心页面
├── docs/       架构、数据契约说明
└── docker-compose.yml
```

## 快速启动（本地开发）

后端：

```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate    # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 7777
```

前端：

```bash
cd frontend
npm install
npm run dev    # http://localhost:7000
```

## Docker Compose 启动

```bash
cp .env.example .env
docker compose up -d --build
docker compose logs -f
```

- 前端: http://localhost:7000
- 后端: http://localhost:7777  (Swagger: /docs)

## 关键环境变量

| 变量 | 说明 | 默认 |
|---|---|---|
| `LLM_PROVIDER` | 可选 `anthropic` / `openai` / `baichuan` / `mock` | `mock`（无网络的离线规则降级） |
| `LLM_API_KEY` | 对应厂商的 API Key | 空 |
| `LLM_MODEL` | 模型名 | 视厂商默认 |
| `GITHUB_TOKEN` | GitHub Token，提升搜索配额 | 空（匿名调用，限流较紧） |
| `BACKEND_URL` | 前端访问后端的 URL | `http://localhost:8000` |

无任何 Key 时也能跑通完整端到端流程：LLM 走规则降级，GitHub 走匿名公开 API。

## MVP 范围

按 `../docs/ai-coding-mvp/05-implementation/01-mvp-scope.md` 执行：
想法输入 → 需求解析 → GitHub 搜索 → 8 维评分 → 候选报告 → 三路径决策 → 需求完善 → AI 协作 / Docker 部署导出。

不实现：内置代码执行 Agent、自动 PR、多云部署、付费、企业权限。
