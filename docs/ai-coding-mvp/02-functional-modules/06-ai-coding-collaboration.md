# 功能模块：AI 编码协作

## 模块目标

在用户确认需求后，把需求、项目上下文和任务拆分转成可交给 Claude Code、Cursor 或本产品内置 Agent 执行的开发任务。

## MVP 范围

MVP 不内置完整代码执行 Agent，优先提供可导出的开发协作材料：

1. 可复制给 Claude Code 的任务 Prompt。
2. 可复制给 Cursor 的开发任务。
3. 可导出的 `issues.md`。
4. 可导出的 `implementation-plan.md`。
5. 可导出的 `docker-compose.yml` / `Dockerfile`。

## P1 范围

后续内置 Agent 能力：

1. 拉取 GitHub 仓库。
2. 分析文件结构。
3. 修改代码。
4. 运行测试。
5. 创建分支。
6. 提交 Pull Request。
7. 生成部署说明。

## 输入

| 字段 | 说明 |
|---|---|
| refined_requirement | 完善后的需求 |
| selected_project | 选定的开源项目 |
| gap_analysis | 功能差距分析 |
| task_breakdown | 开发任务拆分 |
| deployment_plan | 部署方案 |

## 输出

| 输出 | 说明 |
|---|---|
| claude_code_prompt | 给 Claude Code 的执行 Prompt |
| cursor_tasks | 给 Cursor 的任务说明 |
| issues_md | 可导入 GitHub Issues 的任务清单 |
| implementation_plan_md | 实施计划 |
| handoff_package | 统一交付包 |

## Claude Code Prompt 模板

```text
你现在要基于这个开源项目进行二次开发。

目标功能：
...

已有项目结构：
...

需要修改的模块：
...

验收标准：
...

请先阅读 README 和 package.json，然后给出实现计划，再逐步修改代码并运行测试。
```

## MVP 验收

| 项 | 标准 |
|---|---|
| Prompt 可复制 | 输出无需二次整理即可复制给 AI 编码工具 |
| 任务可执行 | 每个任务包含目标、范围、验收标准 |
| 外部工具友好 | 明确 Claude Code / Cursor 分工 |
| 不越界执行 | MVP 不直接修改用户远程仓库 |

