# 功能模块：想法输入与需求解析

## 模块目标

把用户自然语言产品想法解析为结构化需求，并生成可用于 GitHub / Web 搜索的英文关键词。

## 输入

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| idea_text | string | 是 | 用户自然语言描述 |
| preferred_stack | string[] | 否 | 技术栈偏好，例如 Next.js、FastAPI |
| prefer_open_source | boolean | 否 | 是否优先开源项目 |
| need_docker | boolean | 否 | 是否需要 Docker 部署 |

## 输出

```json
{
  "product_type": ["AI 工具", "文档处理", "求职工具"],
  "target_users": ["求职者"],
  "core_objects": ["简历", "岗位 JD", "用户账号", "导出文件"],
  "core_features": ["上传简历", "解析 JD", "生成建议", "导出 PDF"],
  "ai_capabilities": ["文本理解", "改写", "评分", "结构化建议"],
  "possible_stack": ["Next.js", "Python", "PDF parser", "LLM API", "PostgreSQL"],
  "search_keywords": [
    "AI resume builder",
    "resume optimizer",
    "JD resume matching",
    "open source resume parser"
  ],
  "assumptions": ["默认需要用户登录", "默认使用 PostgreSQL"]
}
```

## 处理步骤

1. 检查输入是否为空或过短。
2. 使用 LLM 提取产品类型、目标用户、核心对象和核心功能。
3. 识别 AI 能力、数据存储需求、文件上传需求和部署需求。
4. 生成英文搜索关键词和多组搜索 Query。
5. 生成可编辑的结构化结果。

## MVP 要求

| 要求 | 验收标准 |
|---|---|
| 支持中文输入 | 中文描述能被正确解析 |
| 自动生成英文关键词 | 至少生成 4 个英文关键词 |
| 自动识别核心功能 | 输出不少于 3 个核心功能 |
| 支持用户编辑 | 前端允许编辑解析结果 |

## P1 要求

| 要求 | 说明 |
|---|---|
| 竞品关键词扩展 | 根据产品类型扩展竞品和同类词 |
| 行业分类 | 对需求标注行业领域 |
| 复杂需求拆分 | 将大型需求拆成多个功能模块 |

## 依赖

| 依赖 | 用途 |
|---|---|
| LLM Provider | 结构化解析和关键词生成 |
| Prompt 模板 | 保证输出字段稳定 |
| JSON Schema 校验 | 防止输出结构不可用 |

