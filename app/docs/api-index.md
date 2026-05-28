# 共享数据契约与 API 索引

后端 FastAPI 严格按 `../../docs/ai-coding-mvp/04-data-and-api/02-api-draft.md` 提供端点。前端 SHOULD 通过 `BACKEND_URL` 调用。

## 状态机

```
draft_idea → parsed_requirement → searching_projects → scored_candidates
            → decision_selected → requirement_refined → implementation_planned
            → deployment_generated
```

## 端点清单（MVP）

| Method | Path | 说明 |
|---|---|---|
| POST | `/api/ideas` | 创建想法 |
| GET  | `/api/ideas/{idea_id}` | 想法详情（含状态、关联资源 id） |
| POST | `/api/ideas/{idea_id}/parse` | 同步解析需求（MVP 同步返回） |
| POST | `/api/ideas/{idea_id}/search` | 触发搜索任务，返回 `job_id` |
| GET  | `/api/jobs/{job_id}` | 任务状态 |
| GET  | `/api/ideas/{idea_id}/candidates` | 候选项目列表 |
| POST | `/api/ideas/{idea_id}/score` | 触发评分任务 |
| GET  | `/api/ideas/{idea_id}/report` | 候选报告（含摘要、推荐项目、对比表） |
| POST | `/api/ideas/{idea_id}/decision` | 用户决策（path: try_directly / fork_and_customize / build_from_scratch） |
| POST | `/api/decisions/{decision_id}/refine` | 生成完善需求文档 |
| GET  | `/api/refined-requirements/{id}` | 详情 |
| GET  | `/api/refined-requirements/{id}/export?format=markdown` | 导出 PRD / 任务 / 验收 |
| POST | `/api/decisions/{decision_id}/handoff` | 生成 Claude Code Prompt / Cursor 任务 / issues.md / implementation-plan.md |
| GET  | `/api/handoffs/{id}/export?file=claude_prompt\|cursor\|issues\|plan` | 导出文件 |
| POST | `/api/decisions/{decision_id}/deployment-plan` | 生成 Docker 部署方案 |
| GET  | `/api/deployment-plans/{id}` | 详情（含 Dockerfile、compose、env、deploy_readme） |
| GET  | `/api/deployment-plans/{id}/files/{filename}` | 单文件原文（dockerfile / compose / env_example / readme） |

## 安全约束（与 07-security 对齐）

- `.env.example` 仅占位符，禁止真实 Key。
- 生成 Dockerfile / Compose 通过环境变量读取敏感配置。
- License 评估输出明确声明「不构成法律意见」。
- 服务器不持久化用户上传的 LLM API Key，只走环境变量。
