# MVP 范围定义

## 必须实现

| 能力 | MVP 标准 |
|---|---|
| 想法输入 | 支持中文自然语言输入 |
| 需求解析 | 输出结构化需求和英文搜索关键词 |
| GitHub 搜索 | 返回 5-10 个候选开源项目 |
| 项目评估 | 按 8 个维度打分，总分 100 |
| 候选报告 | 展示推荐结论、项目卡片、对比表 |
| 用户决策 | 支持试用、二开、从零开发三条路径 |
| 需求完善 | 生成 PRD、任务拆分和验收标准 |
| AI 协作导出 | 导出 Claude Code Prompt 和 implementation-plan.md |
| Docker 部署 | 至少支持 Next.js + PostgreSQL 或 FastAPI + PostgreSQL |
| 安全提示 | License、代码安全、API Key 风险提示 |

## 暂不实现

| 能力 | 原因 |
|---|---|
| 内置完整代码执行 Agent | MVP 先做前置选型和规划 |
| 自动创建 PR | 需要更复杂的 GitHub 权限和安全边界 |
| 多云平台部署 | 先验证本地和 VPS Docker Compose |
| 企业级权限系统 | 非 MVP 目标用户 |
| 付费和团队协作 | 产品闭环验证后再做 |

## 建议技术切片

| 切片 | 目标 |
|---|---|
| Slice 1 | 想法输入、解析、关键词生成 |
| Slice 2 | GitHub 搜索、候选项目标准化 |
| Slice 3 | 项目评分、推荐标签、报告页 |
| Slice 4 | 用户决策、需求完善、文档导出 |
| Slice 5 | Docker 检测和模板生成 |
| Slice 6 | Claude Code / Cursor 交付包 |

## MVP 完成定义

MVP 完成不是代码功能全部完善，而是能跑通一条端到端路径：

```text
输入一个产品想法
→ 得到候选项目
→ 看到评分和推荐
→ 选择二开
→ 生成二开文档和 Claude Code Prompt
→ 生成 Docker Compose 部署方案
```

