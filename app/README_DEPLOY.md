# 部署说明 — AI Coding Navigator MVP

适用部署目标（按 `docs/ai-coding-mvp/02-functional-modules/07-docker-deployment.md`）：本地 Docker Compose、VPS Docker Compose。

## 前置

- 已安装 Docker 24+ 和 Docker Compose v2
- （可选）OpenAI 兼容 API Key（项目代码用 `OPENAI_API_KEY` + `OPENAI_BASE_URL`，可指向自建代理）
- （可选）GitHub Token，提升搜索配额

## 一键启动

```bash
cd app
cp .env.example .env       # 填入实际 Key（如有）
docker compose up -d --build
docker compose logs -f
```

打开：

- 前端：http://localhost:3000
- 后端 OpenAPI：http://localhost:8000/docs

## 停止与清理

```bash
docker compose down              # 停止容器，保留镜像
docker compose down --rmi local  # 同时删除本地构建的镜像
```

## 查看日志

```bash
docker compose logs -f backend
docker compose logs -f frontend
```

## 常见错误排查

| 现象 | 原因 | 处理 |
|---|---|---|
| 前端 502 / 502 backend | backend 容器还没就绪 | 等 `docker compose ps` 显示 `healthy` |
| GitHub 搜索 403 | 匿名限流 | 在 `.env` 填 `GITHUB_TOKEN` |
| LLM 调用失败 | Key/Base URL 不通 | 检查 `OPENAI_API_KEY` `OPENAI_BASE_URL`；不填则系统自动降级到内置规则 |
| 端口冲突 | 3000 / 8000 被占 | 修改 `docker-compose.yml` 的 `ports:` 映射 |

## 安全提醒（与 `docs/ai-coding-mvp/07-security/` 对齐）

- `.env` 不提交到 git（`app/.gitignore` 已忽略）
- 系统输出的所有 `.env.example` 只含占位符；不要在生成的 Dockerfile / Compose 里硬编码任何真实凭据
- License 评估只是风险提示，不构成法律意见
- 使用候选项目前先阅读其 Dockerfile 和安装脚本，警惕 postinstall 钩子和未知依赖
