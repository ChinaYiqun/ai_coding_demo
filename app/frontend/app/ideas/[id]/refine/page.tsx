"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams, useRouter } from "next/navigation";
import StepIndicator from "@/components/StepIndicator";
import Loading from "@/components/Loading";
import CodeBlock from "@/components/CodeBlock";
import { api, exportUrl } from "@/lib/api";
import type { DecisionPath, Handoff, RefinedRequirement } from "@/lib/types";

export default function RefinePage({ params }: { params: { id: string } }) {
  const search = useSearchParams();
  const router = useRouter();
  const projectId = search.get("project");
  const pathParam = (search.get("path") as DecisionPath) || "build_from_scratch";

  const [refined, setRefined] = useState<RefinedRequirement | null>(null);
  const [handoff, setHandoff] = useState<Handoff | null>(null);
  const [decisionId, setDecisionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        // 1. Try to find an existing decision and reuse its refined/handoff
        let decisionIdToUse: string | null = null;
        try {
          const existingDecision = await api.getIdeaDecision(params.id);
          // Only reuse if same path (and same project for try/fork paths)
          const sameProject =
            (existingDecision.selected_project_id || null) === (projectId || null);
          if (existingDecision.path === pathParam && sameProject) {
            decisionIdToUse = existingDecision.id;
          }
        } catch {
          // No existing decision; will create new
        }

        if (!decisionIdToUse) {
          const decision = await api.decide(params.id, {
            selected_project_id: projectId,
            path: pathParam,
          });
          decisionIdToUse = decision.decision_id;
        }
        if (cancelled) return;
        setDecisionId(decisionIdToUse);

        // 2. Try to load existing refined; otherwise create
        let refinedData: RefinedRequirement | null = null;
        try {
          refinedData = await api.getRefinedByDecision(decisionIdToUse);
        } catch {
          refinedData = await api.refine(decisionIdToUse);
        }
        if (cancelled) return;
        setRefined(refinedData);

        // 3. Try to load existing handoff; otherwise create
        let handoffData: Handoff | null = null;
        try {
          handoffData = await api.getHandoffByDecision(decisionIdToUse);
        } catch {
          handoffData = await api.handoff(decisionIdToUse);
        }
        if (cancelled) return;
        setHandoff(handoffData);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "生成需求失败");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id, projectId, pathParam]);

  const goDeploy = () => {
    if (!decisionId) return;
    router.push(`/ideas/${params.id}/deploy?decision=${decisionId}`);
  };

  return (
    <div>
      <StepIndicator active="refine" ideaId={params.id} />
      <h1 className="mb-2 text-xl font-semibold text-slate-900">
        {pathParam === "fork_and_customize" && "二开规划"}
        {pathParam === "try_directly" && "试用规划"}
        {pathParam === "build_from_scratch" && "从零开发规划"}
      </h1>

      {error && <div className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {!refined && !error && <Loading message="正在生成 PRD、任务拆分、Claude Code Prompt..." />}

      {refined && (
        <div className="space-y-4">
          {refined.defaults_applied.length > 0 && (
            <div className="rounded-lg border-l-4 border-blue-300 bg-blue-50 p-3 text-xs text-blue-900">
              已应用默认假设：{refined.defaults_applied.join("、")}
            </div>
          )}

          {pathParam === "fork_and_customize" && (
            <section className="grid grid-cols-1 gap-3 md:grid-cols-2">
              <div className="card">
                <h2 className="mb-2 text-sm font-semibold">项目已有功能</h2>
                <ul className="list-disc pl-5 text-sm text-slate-700">
                  {refined.gap_analysis_existing.map((x, i) => (
                    <li key={i}>{x}</li>
                  ))}
                </ul>
              </div>
              <div className="card">
                <h2 className="mb-2 text-sm font-semibold text-amber-700">缺失功能</h2>
                <ul className="list-disc pl-5 text-sm text-slate-700">
                  {refined.gap_analysis_missing.map((x, i) => (
                    <li key={i}>{x}</li>
                  ))}
                </ul>
              </div>
              <div className="card">
                <h2 className="mb-2 text-sm font-semibold">需要修改的模块</h2>
                <ul className="list-disc pl-5 text-sm text-slate-700">
                  {refined.modules_to_modify.map((x, i) => (
                    <li key={i}>{x}</li>
                  ))}
                </ul>
              </div>
              <div className="card">
                <h2 className="mb-2 text-sm font-semibold">新增模块</h2>
                <ul className="list-disc pl-5 text-sm text-slate-700">
                  {refined.modules_to_add.map((x, i) => (
                    <li key={i}>{x}</li>
                  ))}
                </ul>
              </div>
            </section>
          )}

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">功能清单</h2>
            <ul className="list-disc pl-5 text-sm text-slate-700">
              {refined.feature_list.map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </section>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">开发任务拆分</h2>
            <ol className="space-y-3 text-sm">
              {refined.tasks.map((t, i) => {
                const acceptanceLines = t.acceptance
                  ? t.acceptance.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
                  : [];
                return (
                  <li key={i} className="rounded border border-slate-200 p-3">
                    <div className="font-medium text-slate-800">
                      {i + 1}. {t.title}
                    </div>
                    {t.scope && <div className="mt-1 text-slate-600">{t.scope}</div>}
                    {acceptanceLines.length > 0 && (
                      <div className="mt-2 text-xs text-slate-500">
                        验收：
                        <ul className="list-disc pl-5">
                          {acceptanceLines.map((a, j) => (
                            <li key={j}>{a}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>
          </section>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">迭代计划</h2>
            <div className="grid grid-cols-1 gap-3 text-sm md:grid-cols-3">
              {(["mvp", "p1", "p2"] as const).map((k) => (
                <div key={k}>
                  <div className="mb-1 text-xs uppercase tracking-wider text-slate-500">{k}</div>
                  <ul className="list-disc pl-5 text-slate-700">
                    {refined.iteration_plan[k]?.map((it, i) => <li key={i}>{it}</li>) || null}
                  </ul>
                </div>
              ))}
            </div>
          </section>

          {refined.risks.length > 0 && (
            <div className="rounded-lg border-l-4 border-rose-300 bg-rose-50 p-3 text-sm text-rose-900">
              <div className="mb-1 font-medium">风险点</div>
              <ul className="list-disc pl-5">
                {refined.risks.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          )}

          <section className="card">
            <h2 className="mb-3 text-sm font-semibold">导出 / 交付</h2>
            <div className="mb-3 flex flex-wrap gap-2">
              <a
                className="btn-secondary"
                href={exportUrl("refined", refined.id, "markdown")}
                download
              >
                导出 PRD.md
              </a>
              {handoff && (
                <>
                  <a
                    className="btn-secondary"
                    href={exportUrl("handoff", handoff.id, "issues")}
                    download
                  >
                    导出 issues.md
                  </a>
                  <a
                    className="btn-secondary"
                    href={exportUrl("handoff", handoff.id, "plan")}
                    download
                  >
                    导出 implementation-plan.md
                  </a>
                  <a
                    className="btn-secondary"
                    href={exportUrl("handoff", handoff.id, "cursor")}
                    download
                  >
                    导出 cursor-tasks.md
                  </a>
                </>
              )}
            </div>

            {handoff && (
              <div className="space-y-3">
                <div>
                  <h3 className="mb-1 text-xs font-medium text-slate-700">Claude Code Prompt</h3>
                  <CodeBlock code={handoff.claude_code_prompt} filename="claude-code-prompt.md" />
                </div>
              </div>
            )}
          </section>

          <div className="flex justify-end">
            <button type="button" onClick={goDeploy} className="btn-primary" disabled={!decisionId}>
              下一步：生成 Docker 部署方案
            </button>
          </div>
        </div>
      )}

      <p className="mt-6 text-xs text-slate-400">
        生成内容仅作参考；License 评估不构成法律意见；不要把真实密钥写入 .env 或提交到 GitHub。
      </p>
    </div>
  );
}
