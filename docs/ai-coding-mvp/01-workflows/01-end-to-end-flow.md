# 端到端产品流程

## 主流程

```text
用户输入想法
→ AI 解析需求与关键词
→ Web / GitHub 搜索相似项目
→ 项目清洗、去重、打分
→ 生成候选项目报告
→ 用户选择试用 / 二开 / 从零开发
→ 用户补充需求
→ 生成 PRD、技术方案、任务拆分
→ 导出给 Claude Code / Cursor 或进入 AI 编码
→ 生成 Docker 部署方案
→ 本地运行 / 云端部署 / 交付
```

## 阶段拆解

| 阶段 | 输入 | 核心处理 | 输出 |
|---|---|---|---|
| 想法输入 | 用户自然语言描述 | 基础校验、偏好收集 | 原始需求、技术栈偏好、部署偏好 |
| 需求解析 | 原始需求 | LLM 结构化解析、关键词生成 | 结构化需求、搜索 Query |
| 搜索发现 | 搜索 Query | GitHub / Web 搜索、聚合 | 原始项目结果 |
| 项目评估 | 原始项目结果 | 清洗、去重、抓取元数据、评分 | 标准化项目列表 |
| 候选报告 | 标准化项目列表 | 排序、标签、摘要生成 | 可交互候选报告 |
| 用户决策 | 候选报告 | 选择试用、二开、从零开发 | 决策路径 |
| 需求完善 | 决策路径、补充需求 | 默认值补全、PRD 生成 | PRD、任务拆分、验收标准 |
| 开发协作 | PRD、任务拆分 | Prompt / Issue / Plan 生成 | 可导出开发包 |
| 部署方案 | 项目结构或技术栈 | Docker 检测和生成 | Dockerfile、Compose、部署说明 |

## 状态流转

```text
draft_idea
→ parsed_requirement
→ searching_projects
→ scored_candidates
→ decision_selected
→ requirement_refined
→ implementation_planned
→ deployment_generated
```

## 异常路径

| 异常 | 处理方式 |
|---|---|
| 搜索结果不足 | 扩展英文关键词、降低技术栈限制、提示用户补充描述 |
| 结果明显无关 | 展示重试入口，允许编辑解析结果和搜索关键词 |
| License 风险高 | 明确标记风险，不给出法律结论 |
| 项目缺少 Docker | 提供生成 Docker 文件的路径 |
| 用户不选择候选项目 | 进入从零开发路径 |

