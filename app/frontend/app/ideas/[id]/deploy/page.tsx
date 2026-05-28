"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import StepIndicator from "@/components/StepIndicator";
import Loading from "@/components/Loading";
import CodeBlock from "@/components/CodeBlock";
import { api, exportUrl } from "@/lib/api";
import type { DeploymentPlan } from "@/lib/types";

export default function DeployPage({ params }: { params: { id: string } }) {
  const search = useSearchParams();
  const decisionId = search.get("decision");
  const projectId = search.get("project");
  const initialTarget = (search.get("target") as "local" | "vps") || "local";

  const [plan, setPlan] = useState<DeploymentPlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [target, setTarget] = useState<"local" | "vps">(initialTarget);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    (async () => {
      try {
        let p: DeploymentPlan | null = null;
        if (decisionId) {
          // Try to load existing plan first
          try {
            p = await api.getDeploymentByDecision(decisionId, target);
          } catch {
            p = await api.deploy(decisionId, target);
          }
        } else if (projectId) {
          try {
            p = await api.getDeploymentByProject(projectId, target);
          } catch {
            p = await api.deployForProject(projectId, target);
          }
        } else {
          throw new Error("缺少 decision 或 project 参数");
        }
        if (!cancelled && p) {
          setPlan(p);
          setLoading(false);
        }
      } catch (e) {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "生成部署方案失败");
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [decisionId, projectId, target]);

  return (
    <div>
      <StepIndicator active="deploy" ideaId={params.id} />
      <div className="rounded-lg border-l-4 border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
        提醒：License 评估只是风险提示，不构成法律意见 · 不要把真实密钥写入 .env · 使用任何开源项目前先阅读其 Dockerfile 和安装脚本。
      </div>

      <div className="mt-4 mb-2 flex items-center justify-between">
        <h1 className="text-xl font-semibold text-slate-900">Docker 部署方案</h1>
        <div className="flex gap-2 text-xs">
          {(["local", "vps"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTarget(t)}
              className={
                target === t
                  ? "rounded-full bg-brand px-3 py-1 text-white"
                  : "rounded-full border border-slate-300 bg-white px-3 py-1 text-slate-600"
              }
            >
              {t === "local" ? "本地" : "VPS"}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {loading && <Loading message="生成 Dockerfile 和 docker-compose.yml..." />}

      {plan && (
        <div className="space-y-4">
          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">技术栈识别</h2>
            <div className="flex flex-wrap gap-1">
              {plan.detected_stack.length > 0 ? (
                plan.detected_stack.map((s) => (
                  <span key={s} className="chip">
                    {s}
                  </span>
                ))
              ) : (
                <span className="text-sm text-slate-500">未识别（使用通用模板）</span>
              )}
            </div>
            <div className="mt-2 text-xs text-slate-500">
              已有 Dockerfile：{plan.has_existing_dockerfile ? "是" : "否"} · 已有 Compose：
              {plan.has_existing_compose ? "是" : "否"}
            </div>
            {plan.notes && plan.notes.length > 0 && (
              <ul className="mt-2 list-disc pl-5 text-xs text-slate-600">
                {plan.notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            )}
          </section>

          <section>
            <h2 className="mb-2 text-sm font-semibold">Dockerfile</h2>
            <CodeBlock
              code={plan.dockerfile}
              filename="Dockerfile"
              language="dockerfile"
              downloadUrl={exportUrl("deployment", plan.id, "dockerfile")}
            />
          </section>

          <section>
            <h2 className="mb-2 text-sm font-semibold">docker-compose.yml</h2>
            <CodeBlock
              code={plan.docker_compose}
              filename="docker-compose.yml"
              language="yaml"
              downloadUrl={exportUrl("deployment", plan.id, "compose")}
            />
          </section>

          <section>
            <h2 className="mb-2 text-sm font-semibold">.env.example</h2>
            <CodeBlock
              code={plan.env_example}
              filename=".env.example"
              language="dotenv"
              downloadUrl={exportUrl("deployment", plan.id, "env_example")}
            />
            <p className="mt-1 text-xs text-slate-500">所有值均为占位符，不含真实密钥。</p>
          </section>

          {plan.nginx_conf && (
            <section>
              <h2 className="mb-2 text-sm font-semibold">nginx.conf（VPS 专用）</h2>
              <CodeBlock
                code={plan.nginx_conf}
                filename="nginx.conf"
                language="nginx"
                downloadUrl={exportUrl("deployment", plan.id, "nginx")}
              />
              <p className="mt-1 text-xs text-slate-500">
                修改 server_name 为你的域名，并配置 SSL 证书路径。
              </p>
            </section>
          )}

          <section>
            <h2 className="mb-2 text-sm font-semibold">README_DEPLOY.md</h2>
            <CodeBlock
              code={plan.deploy_readme}
              filename="README_DEPLOY.md"
              language="markdown"
              downloadUrl={exportUrl("deployment", plan.id, "readme")}
            />
          </section>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">常用命令</h2>
            <ul className="space-y-1 font-mono text-sm text-slate-700">
              <li>启动：{plan.start_command}</li>
              <li>停止：{plan.stop_command}</li>
              <li>日志：{plan.logs_command}</li>
            </ul>
          </section>

          {plan.troubleshooting.length > 0 && (
            <section className="card">
              <h2 className="mb-2 text-sm font-semibold">常见错误排查</h2>
              <ul className="list-disc pl-5 text-sm text-slate-700">
                {plan.troubleshooting.map((t, i) => (
                  <li key={i}>{t}</li>
                ))}
              </ul>
            </section>
          )}

          <p className="text-xs text-slate-400">{plan.legal_notice}</p>
        </div>
      )}
    </div>
  );
}
