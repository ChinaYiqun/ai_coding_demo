"""Docker deployment plan generator: Next.js / Node-Express / FastAPI."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from ..models import CandidateProject, DeploymentPlan, DeploymentTarget, ParsedRequirement
from ..repository import _new_id


# --------------------- Stack detection ---------------------

def detect_stack(
    parsed: ParsedRequirement,
    selected_project: Optional[CandidateProject],
) -> Tuple[str, List[str]]:
    """Return (primary_stack, full_stack_list).

    primary_stack ∈ {"nextjs", "node", "fastapi"}.
    """
    full: List[str] = []
    primary: Optional[str] = None

    candidates: List[str] = []
    if selected_project:
        candidates.extend(selected_project.tech_stack)
        if selected_project.primary_language:
            candidates.append(selected_project.primary_language)
        candidates.extend(selected_project.topics)
    candidates.extend(parsed.possible_stack)

    norm = [c.lower() for c in candidates if c]

    has_next = any("next" in n for n in norm)
    has_node = any(n in {"node.js", "nodejs", "node", "express"} for n in norm)
    has_fastapi = any("fastapi" in n for n in norm)
    has_python = any(n in {"python", "fastapi"} for n in norm)
    has_postgres = any("postgres" in n for n in norm)
    has_redis = any("redis" in n for n in norm)
    has_nginx = any("nginx" in n for n in norm)

    if has_next:
        primary = "nextjs"
        full.append("Next.js")
    elif has_fastapi or (has_python and not has_node):
        primary = "fastapi"
        full.append("FastAPI")
    elif has_node:
        primary = "node"
        full.append("Node.js + Express")
    else:
        # default
        primary = "fastapi"
        full.append("FastAPI")

    if has_postgres or "PostgreSQL" in parsed.possible_stack:
        full.append("PostgreSQL")
    if has_redis:
        full.append("Redis")
    if has_nginx:
        full.append("Nginx")

    return primary, full


# --------------------- Templates ---------------------


_NEXTJS_DOCKERFILE = """\
# syntax=docker/dockerfile:1.6
FROM node:20-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package*.json ./
COPY --from=builder /app/node_modules ./node_modules
EXPOSE 3000
CMD ["npm", "start"]
"""

_NODE_DOCKERFILE = """\
# syntax=docker/dockerfile:1.6
FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev
COPY . .
ENV NODE_ENV=production
EXPOSE 3000
CMD ["node", "src/server.js"]
"""

_FASTAPI_DOCKERFILE = """\
# syntax=docker/dockerfile:1.6
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""


_DOCKERIGNORE = """\
node_modules
.next
dist
build
__pycache__
*.pyc
.venv
venv
.env
.git
.gitignore
.idea
.vscode
"""


def _nginx_conf_for(primary: str) -> str:
    """Generate Nginx reverse proxy config for VPS deployment."""
    port = "3000" if primary in {"nextjs", "node"} else "8000"
    return f"""\
events {{
    worker_connections 1024;
}}

http {{
    upstream app {{
        server app:{port};
    }}

    # HTTP -> HTTPS redirect
    server {{
        listen 80;
        server_name your-domain.com;
        return 301 https://$host$request_uri;
    }}

    # HTTPS
    server {{
        listen 443 ssl http2;
        server_name your-domain.com;

        ssl_certificate /etc/nginx/ssl/fullchain.pem;
        ssl_certificate_key /etc/nginx/ssl/privkey.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        client_max_body_size 50M;

        location / {{
            proxy_pass http://app;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection 'upgrade';
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_cache_bypass $http_upgrade;
        }}
    }}
}}
"""


def _compose_for(primary: str, full: List[str], target: DeploymentTarget = DeploymentTarget.local) -> str:
    use_postgres = "PostgreSQL" in full
    use_redis = "Redis" in full
    use_nginx = target == DeploymentTarget.vps

    if primary == "nextjs":
        app_block = """\
  app:
    build: .
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: ${DATABASE_URL}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_BASE_URL: ${OPENAI_BASE_URL}
      OPENAI_MODEL: ${OPENAI_MODEL}
    depends_on:"""
    elif primary == "node":
        app_block = """\
  app:
    build: .
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: ${DATABASE_URL}
      JWT_SECRET: ${JWT_SECRET}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
    depends_on:"""
    else:  # fastapi
        app_block = """\
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: ${DATABASE_URL}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_BASE_URL: ${OPENAI_BASE_URL}
      OPENAI_MODEL: ${OPENAI_MODEL}
    depends_on:"""

    # VPS 模式下不暴露应用端口到宿主机，只通过 Nginx 访问
    if use_nginx:
        app_block = app_block.replace('ports:\n      - "3000:3000"', 'expose:\n      - "3000"')
        app_block = app_block.replace('ports:\n      - "8000:8000"', 'expose:\n      - "8000"')

    deps = []
    if use_postgres:
        deps.append("      - db")
    if use_redis:
        deps.append("      - redis")
    if not deps:
        deps.append("      []")

    services = ["services:", app_block, "\n".join(deps)]

    if use_postgres:
        services.append("""
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5""")

    if use_redis:
        services.append("""
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s""")

    if use_nginx:
        port = "3000" if primary in {"nextjs", "node"} else "8000"
        services.append(f"""
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - app
    restart: unless-stopped""")

    volumes = ""
    if use_postgres:
        volumes = "\nvolumes:\n  pgdata:\n"

    header = "version: \"3.9\"\n"
    return header + "\n".join(services) + volumes


def _env_example_for(primary: str, full: List[str]) -> str:
    lines = [
        "# Copy this file to .env and fill in real values. NEVER commit .env to git.",
        "# Placeholders only — replace with your actual configuration.",
        "",
    ]
    if "PostgreSQL" in full:
        lines += [
            "POSTGRES_USER=app",
            "POSTGRES_PASSWORD=changeme-please",
            "POSTGRES_DB=app",
            "DATABASE_URL=postgresql://app:changeme-please@db:5432/app",
            "",
        ]
    if primary in {"nextjs", "fastapi"}:
        lines += [
            "OPENAI_API_KEY=your-openai-key-here",
            "OPENAI_BASE_URL=https://api.openai.com/v1",
            "OPENAI_MODEL=gpt-4o-mini",
            "",
        ]
    if primary == "node":
        lines += [
            "JWT_SECRET=replace-with-strong-random-string",
            "OPENAI_API_KEY=your-openai-key-here",
            "",
        ]
    if "Redis" in full:
        lines += ["REDIS_URL=redis://redis:6379/0", ""]
    return "\n".join(lines).rstrip() + "\n"


def _readme_for(primary: str, full: List[str], target: DeploymentTarget = DeploymentTarget.local) -> str:
    title = {"nextjs": "Next.js 部署", "node": "Node.js + Express 部署", "fastapi": "FastAPI 部署"}[primary]
    port = "3000" if primary in {"nextjs", "node"} else "8000"

    if target == DeploymentTarget.vps:
        return f"""\
# {title} - VPS 生产环境部署

技术栈：{', '.join(full)}

## 准备

1. 确保 VPS 已安装 Docker 和 Docker Compose
2. 配置域名 DNS A 记录指向 VPS IP
3. 复制环境变量模板：
   ```bash
   cp .env.example .env
   ```
4. 在 `.env` 中填入真实配置（数据库密码、API Key 等）
5. 修改 `nginx.conf` 中的 `server_name` 为你的域名

## SSL 证书配置

### 方式 1：使用 Let's Encrypt（推荐）

```bash
# 安装 certbot
sudo apt install certbot

# 生成证书（替换 your-domain.com）
sudo certbot certonly --standalone -d your-domain.com

# 复制证书到项目目录
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ./ssl/
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ./ssl/
sudo chmod 644 ./ssl/*.pem
```

### 方式 2：使用自签名证书（仅测试）

```bash
mkdir -p ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\
  -keyout ssl/privkey.pem -out ssl/fullchain.pem \\
  -subj "/CN=your-domain.com"
```

## 防火墙配置

```bash
# 允许 HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

## 启动

```bash
docker compose up -d --build
```

服务地址：
- HTTP: http://your-domain.com
- HTTPS: https://your-domain.com

## 查看日志

```bash
docker compose logs -f app
docker compose logs -f nginx
```

## 停止

```bash
docker compose down
```

## 数据库迁移

```bash
docker compose exec app <你的迁移命令>
```

## 证书自动续期

Let's Encrypt 证书 90 天过期，设置 cron 自动续期：

```bash
# 编辑 crontab
crontab -e

# 添加每月 1 号凌晨 2 点续期
0 2 1 * * certbot renew --quiet && cp /etc/letsencrypt/live/your-domain.com/*.pem /path/to/project/ssl/ && docker compose restart nginx
```

## 常见错误排查

- **容器起不来**：`docker compose logs app` 查看启动错误。
- **数据库连不上**：确认 `.env` 中的 `DATABASE_URL` 与 compose 中 service 名一致（`db`），并等待健康检查通过。
- **Nginx 502**：应用容器未启动或端口配置错误，检查 `docker compose ps` 和 `nginx.conf`。
- **SSL 证书错误**：确认证书文件路径正确，权限为 644。
- **域名无法访问**：检查 DNS 解析、防火墙规则、Nginx 配置中的 server_name。

## 安全提示

- `.env` 已在 `.dockerignore` 中排除，请勿提交到 Git。
- 不要在镜像中硬编码 API Key，使用环境变量注入。
- 定期更新 Docker 镜像和系统补丁。
- 使用强密码，定期轮换数据库密码和 API Key。
- 考虑配置 fail2ban 防止暴力破解。
- License 评估只是风险提示，不构成法律意见。
"""

    # 本地部署
    return f"""\
# {title}

技术栈：{', '.join(full)}

## 准备

1. 复制环境变量模板：
   ```bash
   cp .env.example .env
   ```
2. 在 `.env` 中填入真实配置（数据库密码、API Key 等）。

## 启动

```bash
docker compose up -d --build
```

服务地址：http://localhost:{port}

## 查看日志

```bash
docker compose logs -f app
```

## 停止

```bash
docker compose down
```

如需删除数据卷（会丢失数据库数据）：

```bash
docker compose down -v
```

## 数据库迁移

进入应用容器执行迁移命令：

```bash
docker compose exec app <你的迁移命令>
```

## 常见错误排查

- **容器起不来**：`docker compose logs app` 查看启动错误。
- **数据库连不上**：确认 `.env` 中的 `DATABASE_URL` 与 compose 中 service 名一致（`db`），并等待健康检查通过。
- **端口冲突**：修改 compose 中的端口映射或停止占用端口的进程。
- **拉取镜像慢**：可在 Docker 配置 registry mirror。

## 安全提示

- `.env` 已在 `.dockerignore` 中排除，请勿提交到 Git。
- 不要在镜像中硬编码 API Key，使用环境变量注入。
- 部署到 VPS 后建议在前置 Nginx / Caddy 上启用 HTTPS。
- License 评估只是风险提示，不构成法律意见。
"""


def build_deployment_plan(
    decision_id: Optional[str],
    parsed: ParsedRequirement,
    selected_project: Optional[CandidateProject],
    target: DeploymentTarget = DeploymentTarget.local,
) -> DeploymentPlan:
    primary, full = detect_stack(parsed, selected_project)
    if primary == "nextjs":
        dockerfile = _NEXTJS_DOCKERFILE
    elif primary == "node":
        dockerfile = _NODE_DOCKERFILE
    else:
        dockerfile = _FASTAPI_DOCKERFILE

    compose = _compose_for(primary, full, target)
    env_example = _env_example_for(primary, full)
    readme = _readme_for(primary, full, target)
    nginx_conf = _nginx_conf_for(primary) if target == DeploymentTarget.vps else ""

    notes: List[str] = []
    if selected_project and selected_project.has_dockerfile:
        notes.append(
            "已检测到原项目自带 Dockerfile，建议优先复用，本模板可作为参考。"
        )
    if selected_project and selected_project.has_compose:
        notes.append(
            "已检测到原项目自带 docker-compose，建议优先复用。"
        )
    notes.append("生成的 .env.example 仅含占位符，不包含真实密钥。")

    if target == DeploymentTarget.vps:
        notes.append("VPS 部署方案包含 Nginx 反向代理和 SSL 配置，需要配置域名和证书。")

    troubleshooting = [
        "容器起不来：执行 `docker compose logs app` 查看启动错误，确认依赖镜像构建成功。",
        "数据库连不上：检查 `.env` 中 `DATABASE_URL` 与 compose 中 service 名一致，并等待 db 健康检查通过。",
        "端口冲突：修改 compose 中 ports 映射的宿主机端口，或停止占用该端口的进程。",
        "拉镜像慢：在 Docker Desktop / daemon.json 中配置国内 registry mirror。",
    ]

    if target == DeploymentTarget.vps:
        troubleshooting.extend([
            "Nginx 502 错误：应用容器未启动或端口配置错误，检查 `docker compose ps` 和 `nginx.conf`。",
            "SSL 证书错误：确认证书文件路径正确，权限为 644，域名与证书匹配。",
            "域名无法访问：检查 DNS 解析、防火墙规则（80/443 端口）、Nginx server_name 配置。",
        ])

    return DeploymentPlan(
        id=_new_id("deploy"),
        decision_id=decision_id,
        project_id=(selected_project.id if selected_project else None),
        detected_stack=full,
        dockerfile=dockerfile,
        docker_compose=compose,
        env_example=env_example,
        deploy_readme=readme,
        nginx_conf=nginx_conf,
        target=target,
        notes=notes,
        has_existing_dockerfile=bool(selected_project and selected_project.has_dockerfile),
        has_existing_compose=bool(selected_project and selected_project.has_compose),
        troubleshooting=troubleshooting,
    )


def get_dockerignore() -> str:
    return _DOCKERIGNORE
