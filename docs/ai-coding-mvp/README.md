# AI Coding MVP 文档拆解索引

本文档集由仓库根目录的 `ai_coding_mvp_product_doc.md` 拆解而来，目标是把产品需求转成便于后续设计、开发、测试和验收的多级子文档。

## 阅读顺序

1. 先读 `00-product/`，确认产品定位、目标用户、成功标准。
2. 再读 `01-workflows/`，理解端到端流程、典型场景和用户决策路径。
3. 再读 `02-functional-modules/`，按模块进入实现设计。
4. 再读 `03-pages/`，把功能模块映射到页面和交互。
5. 再读 `04-data-and-api/`，确定核心领域模型和接口草案。
6. 最后读 `05-implementation/`、`06-integrations/`、`07-security/`，用于排期、集成和安全验收。

## 目录结构

```text
docs/ai-coding-mvp/
├── 00-product/
│   ├── 01-positioning-and-problem.md
│   └── 02-users-goals-success.md
├── 01-workflows/
│   ├── 01-end-to-end-flow.md
│   ├── 02-user-scenarios.md
│   └── 03-decision-paths.md
├── 02-functional-modules/
│   ├── 01-idea-parser.md
│   ├── 02-open-source-search.md
│   ├── 03-project-scoring.md
│   ├── 04-candidate-report.md
│   ├── 05-requirement-refinement.md
│   ├── 06-ai-coding-collaboration.md
│   └── 07-docker-deployment.md
├── 03-pages/
│   └── 01-page-map.md
├── 04-data-and-api/
│   ├── 01-domain-model.md
│   └── 02-api-draft.md
├── 05-implementation/
│   ├── 01-mvp-scope.md
│   ├── 02-task-breakdown.md
│   └── 03-acceptance-checklist.md
├── 06-integrations/
│   └── 01-claude-code.md
└── 07-security/
    └── 01-security-compliance.md
```

## 实现主线

MVP 的主线不是“先生成代码”，而是：

```text
想法输入
→ 需求解析
→ 开源项目搜索
→ 项目清洗与评分
→ 候选项目报告
→ 用户选择试用 / 二开 / 从零开发
→ 需求完善
→ 导出开发任务与 Docker 部署方案
```

## 关键交付物

| 交付物 | 用途 | 关联文档 |
|---|---|---|
| 结构化需求解析结果 | 驱动搜索和需求确认 | `02-functional-modules/01-idea-parser.md` |
| 候选开源项目列表 | 支持项目选型 | `02-functional-modules/02-open-source-search.md` |
| 项目评分和推荐标签 | 支持用户决策 | `02-functional-modules/03-project-scoring.md` |
| 候选项目报告 | 页面展示和导出 | `02-functional-modules/04-candidate-report.md` |
| 二开需求文档 | 交给开发者或 AI 编码工具 | `02-functional-modules/05-requirement-refinement.md` |
| AI 编码任务 Prompt | 交给 Claude Code / Cursor 执行 | `02-functional-modules/06-ai-coding-collaboration.md` |
| Docker 部署方案 | 支持本地和 VPS 部署 | `02-functional-modules/07-docker-deployment.md` |

