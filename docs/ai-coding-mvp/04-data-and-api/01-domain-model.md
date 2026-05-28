# 核心领域模型草案

## 领域对象

| 对象 | 说明 |
|---|---|
| Idea | 用户输入的原始产品想法 |
| ParsedRequirement | 结构化需求解析结果 |
| SearchQuery | 搜索关键词和 Query |
| CandidateProject | 候选开源项目 |
| ProjectScore | 项目评分结果 |
| CandidateReport | 候选项目报告 |
| UserDecision | 用户选择的路径 |
| RefinedRequirement | 完善后的需求文档 |
| ImplementationTask | 开发任务 |
| DeploymentPlan | Docker 部署方案 |

## Idea

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 想法 ID |
| user_id | string | 用户 ID，可匿名 |
| idea_text | text | 原始描述 |
| preferred_stack | string[] | 技术栈偏好 |
| prefer_open_source | boolean | 是否优先开源 |
| need_docker | boolean | 是否需要 Docker |
| created_at | datetime | 创建时间 |

## ParsedRequirement

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 解析 ID |
| idea_id | string | 关联 Idea |
| product_type | string[] | 产品类型 |
| target_users | string[] | 目标用户 |
| core_objects | string[] | 核心对象 |
| core_features | string[] | 核心功能 |
| ai_capabilities | string[] | AI 能力 |
| possible_stack | string[] | 可能技术栈 |
| search_keywords | string[] | 搜索关键词 |
| assumptions | string[] | 自动补全假设 |

## CandidateProject

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 项目 ID |
| idea_id | string | 关联 Idea |
| name | string | 项目名 |
| url | string | 项目链接 |
| description | text | 简介 |
| stars | number | Stars |
| forks | number | Forks |
| last_updated_at | datetime | 最近更新时间 |
| primary_language | string | 主要语言 |
| tech_stack | string[] | 技术栈 |
| license | string | License |
| has_dockerfile | boolean | 是否有 Dockerfile |
| has_compose | boolean | 是否有 Compose |
| has_demo | boolean | 是否有 Demo |
| readme_summary | text | README 摘要 |

## ProjectScore

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 评分 ID |
| project_id | string | 项目 ID |
| total_score | number | 总分 |
| feature_match | number | 功能匹配 |
| activity | number | 活跃度 |
| community | number | 社区热度 |
| license_score | number | License 友好度 |
| docker_score | number | Docker 支持 |
| docs_score | number | 文档质量 |
| stack_match | number | 技术栈匹配 |
| complexity | number | 代码复杂度 |
| recommendation | string | 推荐标签 |
| reasons | string[] | 推荐原因 |
| risks | string[] | 风险 |

## UserDecision

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 决策 ID |
| idea_id | string | 关联 Idea |
| selected_project_id | string | 选定项目，可为空 |
| path | enum | try_directly / fork_and_customize / build_from_scratch |
| reason | text | 用户选择理由 |

## DeploymentPlan

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 部署方案 ID |
| project_id | string | 项目 ID，可为空 |
| detected_stack | string[] | 识别技术栈 |
| dockerfile | text | 生成 Dockerfile |
| docker_compose | text | 生成 Compose |
| env_example | text | 生成环境变量模板 |
| deploy_readme | text | 部署说明 |
| target | enum | local / vps / cloud |

