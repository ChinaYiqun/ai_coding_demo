# 开发任务拆分

## Epic 1：需求解析

| 任务 | 输出 | 验收 |
|---|---|---|
| 设计解析 Prompt | Prompt 模板 | 能稳定输出 JSON |
| 实现解析 API | `/api/ideas/{id}/parse` | 中文输入可解析 |
| 实现解析结果编辑 | 前端表单 | 用户可修改字段 |
| 关键词生成 | 英文关键词数组 | 至少 4 个搜索关键词 |

## Epic 2：搜索发现

| 任务 | 输出 | 验收 |
|---|---|---|
| GitHub Search 封装 | GitHub 搜索服务 | 能按 Query 返回仓库 |
| README 和元数据抓取 | 项目元数据 | 能获取 License、README、文件树 |
| 去重和过滤 | 候选列表 | 同 URL 不重复 |
| Web 搜索接入 | Web 结果补充 | 可选降级路径 |

## Epic 3：项目评分

| 任务 | 输出 | 验收 |
|---|---|---|
| 评分模型实现 | 8 维评分 | 总分 100 |
| License 风险识别 | 风险标签 | 高风险 License 被标记 |
| Docker 支持检测 | Docker 维度分 | 能识别 Dockerfile 和 Compose |
| 推荐标签生成 | 推荐结论 | 每个项目有推荐动作 |

## Epic 4：报告和决策

| 任务 | 输出 | 验收 |
|---|---|---|
| 候选项目卡片 | 卡片 UI | 字段完整 |
| 对比表 | 对比 UI | 支持多项目横向比较 |
| 推荐摘要 | 文本摘要 | 能解释推荐原因 |
| 决策接口 | 决策记录 | 支持三条路径 |

## Epic 5：需求完善和导出

| 任务 | 输出 | 验收 |
|---|---|---|
| 默认值补全 | 补全策略 | 缺失登录、数据库、部署能默认处理 |
| PRD 生成 | Markdown 文档 | 可导出 |
| Gap Analysis | 二开差异分析 | 能区分已有和缺失功能 |
| 开发任务生成 | 任务清单 | 每个任务有验收标准 |

## Epic 6：Docker 部署

| 任务 | 输出 | 验收 |
|---|---|---|
| 技术栈检测 | detected_stack | 能识别 Next.js / FastAPI |
| Docker 文件检测 | 检测结果 | 能判断已有文件 |
| 模板生成 | Dockerfile / Compose | 能覆盖 MVP 技术栈 |
| 部署说明生成 | README_DEPLOY.md | 包含启动、停止、日志、排查 |

## Epic 7：AI 编码协作

| 任务 | 输出 | 验收 |
|---|---|---|
| Claude Code Prompt | Prompt 文本 | 可直接复制执行 |
| Cursor 任务说明 | Task 文本 | 结构清晰 |
| issues.md 导出 | Markdown 文件 | 可作为 GitHub Issue 输入 |
| implementation-plan.md 导出 | 实施计划 | 包含阶段和验收 |

