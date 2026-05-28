# 功能模块：Docker 部署

## 模块目标

帮助用户把选定开源项目或新生成项目 Docker 化，输出可执行的本地和 VPS 部署方案。

## 核心能力

1. 检测项目是否已有 Dockerfile。
2. 检测是否已有 docker-compose.yml。
3. 识别项目技术栈。
4. 生成 Dockerfile。
5. 生成 docker-compose.yml。
6. 生成 `.env.example`。
7. 生成部署说明。
8. 生成健康检查和日志查看命令。

## MVP 支持技术栈

```text
Next.js
Node.js / Express
Python FastAPI
PostgreSQL
Redis
Nginx
```

## 输入

| 字段 | 说明 |
|---|---|
| project_url | 开源项目地址，可为空 |
| project_files | 文件树、README、package.json 等分析结果 |
| detected_stack | 识别出的技术栈 |
| deployment_target | local 或 vps |
| env_requirements | 环境变量需求 |

## 输出内容

```text
Dockerfile
.dockerignore
docker-compose.yml
.env.example
README_DEPLOY.md
启动命令
停止命令
查看日志命令
数据库迁移命令
常见错误排查
```

## 示例命令

```bash
docker compose up -d --build
docker compose logs -f app
docker compose down
```

## 部署目标

| 阶段 | 目标 |
|---|---|
| MVP | 本地 Docker Compose |
| MVP | VPS Docker Compose |
| P1 | Railway、Render、Fly.io、DigitalOcean |
| P1 | AWS ECS、Kubernetes 简化模板 |

## MVP 验收

| 项 | 标准 |
|---|---|
| 文件检测 | 能识别已有 Dockerfile 和 Compose |
| 文件生成 | 能为至少一种主流技术栈生成可运行模板 |
| 环境变量 | 生成 `.env.example`，不写入真实密钥 |
| 部署说明 | 包含启动、停止、日志、排查命令 |

