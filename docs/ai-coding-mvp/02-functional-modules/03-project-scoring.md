# 功能模块：开源项目评估与打分

## 模块目标

对搜索结果进行标准化评分，帮助用户判断项目是否适合直接试用、二次开发或放弃。

## 评分维度

总分 100 分。

| 维度 | 权重 | 说明 |
|---|---:|---|
| 功能匹配度 | 30 | 是否接近用户想法 |
| 活跃度 | 15 | 最近提交、Issue、PR 是否活跃 |
| 社区热度 | 10 | Stars、Forks、讨论量 |
| License 友好度 | 10 | MIT / Apache / BSD 更适合商用二开 |
| Docker 支持 | 10 | 是否有 Dockerfile / Compose / 部署文档 |
| 文档质量 | 10 | README、环境变量、启动说明是否完整 |
| 技术栈匹配 | 10 | 是否符合用户偏好的技术栈 |
| 代码复杂度 | 5 | 项目结构是否清晰、是否容易改造 |

## 推荐标签

```text
推荐直接试用
推荐二次开发
可参考但不建议直接使用
不建议使用
License 风险
维护风险
部署风险
```

## 输入

| 字段 | 说明 |
|---|---|
| parsed_requirement | 结构化需求 |
| candidate_projects | 标准化候选项目列表 |
| user_preferences | 技术栈、部署、License 偏好 |

## 输出

```json
{
  "project_url": "https://github.com/example/project",
  "score": 84,
  "dimension_scores": {
    "feature_match": 27,
    "activity": 12,
    "community": 8,
    "license": 10,
    "docker": 8,
    "docs": 8,
    "stack_match": 8,
    "complexity": 3
  },
  "recommendation": "推荐二次开发",
  "reasons": ["功能匹配度高", "MIT License", "已有 Docker Compose"],
  "risks": ["后端架构较复杂，需要熟悉 FastAPI 和 Celery"]
}
```

## 处理步骤

1. 计算需求关键词与 README / Description / Topics 的匹配度。
2. 根据提交时间、Issue、PR 计算活跃度。
3. 根据 Stars、Forks 计算社区热度。
4. 根据 License 类型计算商用二开友好度。
5. 检测 Dockerfile、Compose 和部署文档。
6. 根据 README 完整度评估文档质量。
7. 根据用户偏好计算技术栈匹配。
8. 根据目录结构和依赖复杂度估算二开难度。
9. 生成总分、标签、推荐原因和风险。

## MVP 验收

| 项 | 标准 |
|---|---|
| 总分 | 每个候选项目都有 0-100 分 |
| 维度分 | 至少输出 8 个维度 |
| 推荐标签 | 每个项目至少 1 个推荐标签 |
| 风险解释 | License、维护、部署风险可解释 |

