# API 草案

## 设计原则

1. API 先服务 MVP 主流程。
2. 每个长任务返回任务 ID，前端通过状态接口轮询或订阅。
3. 搜索、评分、报告生成可以拆成异步任务。
4. 不在 API 响应中返回真实 API Key 或敏感凭据。

## 想法解析

```http
POST /api/ideas
```

请求：

```json
{
  "idea_text": "我想做一个 AI 会议纪要工具...",
  "preferred_stack": ["Next.js", "PostgreSQL"],
  "prefer_open_source": true,
  "need_docker": true
}
```

响应：

```json
{
  "idea_id": "idea_123",
  "status": "created"
}
```

```http
POST /api/ideas/{idea_id}/parse
```

响应：

```json
{
  "parsed_requirement_id": "req_123",
  "product_type": ["AI 工具"],
  "core_features": ["上传录音", "自动转写", "总结重点"],
  "search_keywords": ["AI meeting notes open source", "audio transcription summary"]
}
```

## 开源项目搜索

```http
POST /api/ideas/{idea_id}/search
```

响应：

```json
{
  "job_id": "job_search_123",
  "status": "queued"
}
```

```http
GET /api/jobs/{job_id}
```

响应：

```json
{
  "job_id": "job_search_123",
  "status": "completed",
  "result_ref": "/api/ideas/idea_123/candidates"
}
```

```http
GET /api/ideas/{idea_id}/candidates
```

响应：

```json
{
  "items": [
    {
      "id": "proj_123",
      "name": "example/project",
      "url": "https://github.com/example/project",
      "stars": 1200,
      "license": "MIT",
      "has_dockerfile": true
    }
  ]
}
```

## 项目评分

```http
POST /api/ideas/{idea_id}/score
```

响应：

```json
{
  "job_id": "job_score_123",
  "status": "queued"
}
```

```http
GET /api/ideas/{idea_id}/report
```

响应：

```json
{
  "summary": "共找到 8 个候选项目，其中 3 个适合二开。",
  "recommended_project_id": "proj_123",
  "projects": []
}
```

## 用户决策

```http
POST /api/ideas/{idea_id}/decision
```

请求：

```json
{
  "selected_project_id": "proj_123",
  "path": "fork_and_customize"
}
```

响应：

```json
{
  "decision_id": "decision_123",
  "next_step": "refine_requirement"
}
```

## 需求完善与导出

```http
POST /api/decisions/{decision_id}/refine
```

响应：

```json
{
  "refined_requirement_id": "refined_123",
  "status": "completed"
}
```

```http
GET /api/refined-requirements/{id}/export?format=markdown
```

## Docker 部署方案

```http
POST /api/decisions/{decision_id}/deployment-plan
```

响应：

```json
{
  "deployment_plan_id": "deploy_123",
  "status": "completed"
}
```

```http
GET /api/deployment-plans/{id}
```

