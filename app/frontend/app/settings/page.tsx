"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Settings = {
  github_token: string;
  openai_api_key: string;
  openai_base_url: string;
  openai_model: string;
};

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings>({
    github_token: "",
    openai_api_key: "",
    openai_base_url: "",
    openai_model: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [showGithubToken, setShowGithubToken] = useState(false);
  const [showApiKey, setShowApiKey] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const data = await api.getSettings();
        setSettings(data);
      } catch (e) {
        setMessage({ type: "error", text: e instanceof Error ? e.message : "加载失败" });
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMessage(null);
    try {
      await api.updateSettings(settings);
      setMessage({ type: "success", text: "保存成功！配置将在下次请求时生效。" });
    } catch (e) {
      setMessage({ type: "error", text: e instanceof Error ? e.message : "保存失败" });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="text-slate-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl p-6">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">系统设置</h1>
        <a href="/" className="text-sm text-brand hover:underline">
          ← 返回首页
        </a>
      </div>

      {message && (
        <div
          className={`mb-4 rounded-lg p-4 text-sm ${
            message.type === "success"
              ? "bg-emerald-50 text-emerald-700"
              : "bg-rose-50 text-rose-700"
          }`}
        >
          {message.text}
        </div>
      )}

      <div className="space-y-6">
        <section className="card">
          <h2 className="mb-4 text-lg font-semibold text-slate-800">GitHub 配置</h2>
          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">
                GitHub Token
                <span className="ml-2 text-xs font-normal text-slate-500">
                  （可选，但强烈建议填写以提高限流额度）
                </span>
              </label>
              <div className="relative">
                <input
                  type={showGithubToken ? "text" : "password"}
                  className="w-full rounded border border-slate-300 px-3 py-2 pr-20 text-sm focus:border-brand focus:outline-none"
                  placeholder="ghp_xxxxxxxxxxxx"
                  value={settings.github_token}
                  onChange={(e) => setSettings({ ...settings, github_token: e.target.value })}
                />
                <button
                  type="button"
                  onClick={() => setShowGithubToken(!showGithubToken)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-700"
                >
                  {showGithubToken ? "隐藏" : "显示"}
                </button>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                匿名调用限流 60 次/小时，带 Token 可提升至 5000 次/小时。
                <a
                  href="https://github.com/settings/tokens/new?description=AI%20Coding%20Navigator&scopes="
                  target="_blank"
                  rel="noopener noreferrer"
                  className="ml-1 text-brand hover:underline"
                >
                  点击获取 Token →
                </a>
              </p>
            </div>
          </div>
        </section>

        <section className="card">
          <h2 className="mb-4 text-lg font-semibold text-slate-800">LLM 配置</h2>
          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">API Key</label>
              <div className="relative">
                <input
                  type={showApiKey ? "text" : "password"}
                  className="w-full rounded border border-slate-300 px-3 py-2 pr-20 text-sm focus:border-brand focus:outline-none"
                  placeholder="sk-xxxxxxxxxxxx"
                  value={settings.openai_api_key}
                  onChange={(e) => setSettings({ ...settings, openai_api_key: e.target.value })}
                />
                <button
                  type="button"
                  onClick={() => setShowApiKey(!showApiKey)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-700"
                >
                  {showApiKey ? "隐藏" : "显示"}
                </button>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Base URL</label>
              <input
                type="text"
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm focus:border-brand focus:outline-none"
                placeholder="https://api.openai.com/v1"
                value={settings.openai_base_url}
                onChange={(e) => setSettings({ ...settings, openai_base_url: e.target.value })}
              />
              <p className="mt-1 text-xs text-slate-500">
                支持 OpenAI 兼容协议的任何代理或服务
              </p>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">模型名称</label>
              <input
                type="text"
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm focus:border-brand focus:outline-none"
                placeholder="gpt-4o"
                value={settings.openai_model}
                onChange={(e) => setSettings({ ...settings, openai_model: e.target.value })}
              />
              <p className="mt-1 text-xs text-slate-500">
                常见模型：gpt-4o, gpt-5.4, deepseek-v4-flash, kimi-k2.6
              </p>
            </div>
          </div>
        </section>

        <div className="flex justify-end gap-3">
          <button
            onClick={() => location.href = "/"}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            取消
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand/90 disabled:opacity-50"
          >
            {saving ? "保存中..." : "保存配置"}
          </button>
        </div>
      </div>

      <div className="mt-8 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
        <p className="font-semibold">注意事项：</p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>配置保存后会写入后端的 .env 文件，立即生效</li>
          <li>GitHub Token 不需要任何权限（scope），只用于提高公开仓库的访问限流</li>
          <li>LLM 配置用于需求解析、评分原因生成、部署方案生成等功能</li>
          <li>所有配置仅存储在本地，不会上传到任何第三方服务</li>
        </ul>
      </div>
    </div>
  );
}
