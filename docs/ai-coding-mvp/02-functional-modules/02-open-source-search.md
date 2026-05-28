# 功能模块：Web / GitHub 搜索

## 模块目标

基于需求解析结果，自动搜索相似开源项目，并输出可被评分模块消费的标准化候选项目。

## 搜索来源

| 阶段 | 来源 |
|---|---|
| MVP | GitHub Repository Search |
| MVP | GitHub README / Topics / Description |
| MVP | Web 搜索结果 |
| P1 | Hacker News、Reddit、Product Hunt、Awesome Lists |
| P1 | GitLab、Gitee、Docker Hub、GHCR |

## Query 生成策略

```text
核心功能关键词：AI resume optimizer open source
技术栈关键词：Next.js resume builder GitHub
部署关键词：resume parser docker compose
场景关键词：job description resume matching open source
```

## 输入

| 字段 | 类型 | 说明 |
|---|---|---|
| search_keywords | string[] | 需求解析生成的英文关键词 |
| preferred_stack | string[] | 用户偏好的技术栈 |
| need_docker | boolean | 是否优先 Docker 支持 |
| max_results | number | MVP 默认 10 |

## 输出字段

| 字段 | 说明 |
|---|---|
| name | 项目名 |
| url | 项目链接 |
| description | 简介 |
| stars | Stars |
| forks | Forks |
| last_updated_at | 最近更新时间 |
| primary_language | 主要语言 |
| tech_stack | 技术栈 |
| license | License |
| has_dockerfile | 是否有 Dockerfile |
| has_compose | 是否有 docker-compose.yml |
| has_demo | 是否有在线 Demo |
| readme_quality | README 完整度 |
| issue_activity | Issues 活跃度 |
| pr_activity | PR 活跃度 |

## 处理步骤

1. 根据解析结果生成多组 Query。
2. 调用 GitHub Search API 获取候选仓库。
3. 对候选仓库补充 README、License、文件树和最近提交信息。
4. 调用 Web 搜索补充非 GitHub 线索。
5. 按仓库 URL 去重。
6. 排除明显无关项目。
7. 输出 5-10 个候选项目。

## MVP 要求

| 要求 | 验收标准 |
|---|---|
| 返回候选项目 | 5-10 个 |
| 支持排序 | 相关性、Stars、最近更新、License、Docker |
| 支持去重 | 同一仓库只出现一次 |
| 支持排除无关项 | 明显无关项目不进入最终候选 |

## 风险

| 风险 | 处理 |
|---|---|
| GitHub API 限流 | 使用缓存、降级到 Web 搜索、提示稍后重试 |
| 搜索关键词太泛 | 让用户编辑解析结果或增加技术栈限制 |
| README 抓取失败 | 保留基础仓库信息并标记文档缺失 |

