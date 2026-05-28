# 安全与合规需求

## License 风险

系统必须明确提醒：

```text
License 评估只是风险提示，不构成法律意见。
如用于商业化，应咨询专业法律顾问。
```

## License 处理要求

| 要求 | 标准 |
|---|---|
| 展示 License | 每个候选项目必须展示 License |
| 标记风险 | GPL、AGPL、未知 License 需要明确提示 |
| 不给法律结论 | 只做风险提示，不输出法律意见 |
| 保留来源 | License 信息应关联仓库来源 |

## 代码安全

系统需要提示用户：

```text
不要直接运行不可信开源项目
先阅读 Dockerfile 和安装脚本
警惕 postinstall 脚本
警惕恶意依赖
警惕硬编码密钥
```

## API Key 安全

系统不得：

```text
明文保存用户 API Key
把用户 API Key 写入生成代码
把密钥提交到 GitHub
```

系统应：

```text
使用环境变量
生成 .env.example
提示用户使用 Secret Manager
```

## 生成文件安全要求

| 文件 | 要求 |
|---|---|
| `.env.example` | 只能包含占位符 |
| `Dockerfile` | 不内嵌密钥，不下载未知脚本 |
| `docker-compose.yml` | 通过环境变量读取敏感配置 |
| `README_DEPLOY.md` | 提醒用户不要提交 `.env` |

## MVP 验收

| 项 | 标准 |
|---|---|
| License 风险 | 报告中必须有风险提示 |
| API Key | 生成内容不得出现真实密钥 |
| 安装脚本 | 对可疑安装步骤给出提醒 |
| Docker | 生成模板使用环境变量和占位符 |

