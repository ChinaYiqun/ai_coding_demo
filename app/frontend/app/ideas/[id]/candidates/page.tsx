"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import StepIndicator from "@/components/StepIndicator";
import ProjectCard from "@/components/ProjectCard";
import ComparisonTable from "@/components/ComparisonTable";
import RiskBanner from "@/components/RiskBanner";
import Loading from "@/components/Loading";
import { api, pollJob } from "@/lib/api";
import type { CandidateReport } from "@/lib/types";

type Filters = {
  license: string;
  minStars: number;
  dockerOnly: boolean;
  language: string;
  reco: string;
};

const SORTS = [
  { key: "score", label: "综合评分" },
  { key: "stars", label: "Stars" },
  { key: "updated", label: "最近更新" },
];

export default function CandidatesPage({ params }: { params: { id: string } }) {
  const search = useSearchParams();
  const initialJob = search.get("job");

  const [stage, setStage] = useState<"searching" | "scoring" | "ready" | "error">("searching");
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<CandidateReport | null>(null);
  const [progress, setProgress] = useState<string[]>([]);
  const [filters, setFilters] = useState<Filters>({
    license: "",
    minStars: 0,
    dockerOnly: false,
    language: "",
    reco: "",
  });
  const [sort, setSort] = useState("score");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        // 1. Try to load an existing report first (fast path on revisit)
        try {
          const r = await api.getReport(params.id);
          if (!cancelled) {
            setReport(r);
            setStage("ready");
            return;
          }
        } catch {
          // No report yet, fall through to search/score
        }

        let jobId = initialJob;
        if (!jobId) {
          const j = await api.startSearch(params.id);
          jobId = j.job_id;
        }
        await pollJob(jobId, {
          intervalMs: 1500,
          timeoutMs: 90000,
          onProgress: (logs) => !cancelled && setProgress(logs),
        });
        if (cancelled) return;

        setStage("scoring");
        setProgress([]);
        const scoreJob = await api.startScore(params.id);
        await pollJob(scoreJob.job_id, {
          intervalMs: 1500,
          timeoutMs: 90000,
          onProgress: (logs) => !cancelled && setProgress(logs),
        });
        if (cancelled) return;

        const r = await api.getReport(params.id);
        if (!cancelled) {
          setReport(r);
          setStage("ready");
        }
      } catch (e) {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "搜索/评分失败");
          setStage("error");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id, initialJob]);

  const items = useMemo(() => {
    if (!report) return [];
    let list = [...report.projects];
    if (filters.license) list = list.filter((i) => (i.project.license || "").includes(filters.license));
    if (filters.minStars > 0) list = list.filter((i) => i.project.stars >= filters.minStars);
    if (filters.dockerOnly) list = list.filter((i) => i.project.has_dockerfile || i.project.has_compose);
    if (filters.language)
      list = list.filter((i) => (i.project.primary_language || "").toLowerCase() === filters.language.toLowerCase());
    if (filters.reco) list = list.filter((i) => i.score.recommendation === filters.reco);

    list.sort((a, b) => {
      if (sort === "stars") return b.project.stars - a.project.stars;
      if (sort === "updated")
        return (b.project.last_updated_at || "").localeCompare(a.project.last_updated_at || "");
      return b.score.total_score - a.score.total_score;
    });
    return list;
  }, [report, filters, sort]);

  const allRisks = useMemo(() => {
    const set = new Set<string>();
    report?.projects.forEach((p) => p.score.risks.forEach((r) => set.add(r)));
    return Array.from(set).slice(0, 5);
  }, [report]);

  return (
    <div>
      <StepIndicator active="candidates" ideaId={params.id} />
      <h1 className="mb-2 text-xl font-semibold text-slate-900">候选开源项目</h1>

      {stage === "searching" && (
        <div>
          <Loading message="正在搜索 GitHub 候选项目（约 30 秒）..." />
          {progress.length > 0 && (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-medium text-slate-600 mb-2">搜索进度：</div>
              <ul className="space-y-1 text-xs text-slate-700">
                {progress.map((log, i) => (
                  <li key={i}>• {log}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
      {stage === "scoring" && (
        <div>
          <Loading message="正在按 8 个维度评分..." />
          {progress.length > 0 && (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-medium text-slate-600 mb-2">评分进度：</div>
              <ul className="space-y-1 text-xs text-slate-700">
                {progress.map((log, i) => (
                  <li key={i}>• {log}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
      {stage === "error" && (
        <div className="rounded-lg bg-rose-50 p-4 text-sm text-rose-700">
          失败：{error}
          <button
            className="ml-3 rounded bg-rose-600 px-2 py-1 text-white"
            onClick={() => location.reload()}
          >
            重试
          </button>
        </div>
      )}

      {report && (
        <>
          <div className="card mb-4">
            <div className="text-sm text-slate-700">{report.summary}</div>
            {report.next_actions.length > 0 && (
              <ul className="mt-3 list-disc pl-5 text-xs text-slate-500">
                {report.next_actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            )}
          </div>

          {allRisks.length > 0 && <RiskBanner items={allRisks} />}

          <div className="my-4 flex flex-wrap items-center gap-3 text-xs">
            <select
              className="rounded border border-slate-300 px-2 py-1"
              value={filters.license}
              onChange={(e) => setFilters({ ...filters, license: e.target.value })}
            >
              <option value="">License: 全部</option>
              <option value="MIT">MIT</option>
              <option value="Apache">Apache</option>
              <option value="BSD">BSD</option>
              <option value="GPL">GPL</option>
              <option value="AGPL">AGPL</option>
            </select>
            <input
              type="number"
              min={0}
              className="w-20 rounded border border-slate-300 px-2 py-1"
              value={filters.minStars}
              onChange={(e) => setFilters({ ...filters, minStars: Number(e.target.value) || 0 })}
              placeholder="Stars≥"
            />
            <label className="flex items-center gap-1">
              <input
                type="checkbox"
                checked={filters.dockerOnly}
                onChange={(e) => setFilters({ ...filters, dockerOnly: e.target.checked })}
              />
              仅显示 Docker
            </label>
            <input
              type="text"
              placeholder="语言"
              className="w-24 rounded border border-slate-300 px-2 py-1"
              value={filters.language}
              onChange={(e) => setFilters({ ...filters, language: e.target.value })}
            />
            <select
              className="rounded border border-slate-300 px-2 py-1"
              value={filters.reco}
              onChange={(e) => setFilters({ ...filters, reco: e.target.value })}
            >
              <option value="">推荐: 全部</option>
              <option value="推荐直接试用">推荐直接试用</option>
              <option value="推荐二次开发">推荐二次开发</option>
              <option value="可参考但不建议直接使用">可参考</option>
              <option value="不建议使用">不建议使用</option>
            </select>
            <select
              className="rounded border border-slate-300 px-2 py-1"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
            >
              {SORTS.map((s) => (
                <option key={s.key} value={s.key}>
                  排序: {s.label}
                </option>
              ))}
            </select>
            <span className="ml-auto text-slate-500">{items.length} / {report.projects.length}</span>
          </div>

          <ComparisonTable items={items} />

          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
            {items.map((it) => (
              <ProjectCard key={it.project.id} ideaId={params.id} item={it} />
            ))}
          </div>

          <div className="mt-6 rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-600">
            没有合适的项目？
            <a
              href={`/ideas/${params.id}/refine?path=build_from_scratch`}
              className="ml-2 text-brand"
            >
              选择从零开发 →
            </a>
          </div>
          <p className="mt-3 text-xs text-slate-400">{report.legal_notice}</p>
        </>
      )}
    </div>
  );
}
