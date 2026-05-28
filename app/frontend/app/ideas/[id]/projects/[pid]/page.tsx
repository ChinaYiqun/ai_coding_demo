"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import StepIndicator from "@/components/StepIndicator";
import Loading from "@/components/Loading";
import ScoreRadar from "@/components/ScoreRadar";
import Markdown from "@/components/Markdown";
import { api } from "@/lib/api";
import type { CandidateReport, ScoredProject } from "@/lib/types";

const DIMENSIONS: Array<{ key: keyof ScoredProject["score"]; label: string; max: number }> = [
  { key: "feature_match", label: "功能匹配", max: 30 },
  { key: "activity", label: "活跃度", max: 15 },
  { key: "community", label: "社区热度", max: 10 },
  { key: "license_score", label: "License", max: 10 },
  { key: "docker_score", label: "Docker", max: 10 },
  { key: "docs_score", label: "文档质量", max: 10 },
  { key: "stack_match", label: "技术栈", max: 10 },
  { key: "complexity", label: "复杂度", max: 5 },
];

export default function ProjectDetailPage({
  params,
}: {
  params: { id: string; pid: string };
}) {
  const [report, setReport] = useState<CandidateReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const r: CandidateReport = await api.getReport(params.id);
        if (!cancelled) setReport(r);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "加载失败");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id]);

  const item = useMemo(
    () => report?.projects.find((p) => p.project.id === params.pid) || null,
    [report, params.pid]
  );

  const averages = useMemo(() => {
    if (!report || report.projects.length === 0) return null;
    const n = report.projects.length;
    const acc: Record<string, number> = {};
    for (const d of DIMENSIONS) acc[d.key as string] = 0;
    for (const p of report.projects) {
      for (const d of DIMENSIONS) {
        acc[d.key as string] += Number(p.score[d.key]) || 0;
      }
    }
    const avg: Record<string, number> = {};
    for (const d of DIMENSIONS) avg[d.key as string] = acc[d.key as string] / n;
    const total =
      report.projects.reduce((s, p) => s + p.score.total_score, 0) / n;
    return { dims: avg, total };
  }, [report]);

  const radarCurrent = item
    ? DIMENSIONS.map((d) => ({
        label: d.label,
        value: Number(item.score[d.key]) || 0,
        max: d.max,
      }))
    : [];

  const radarAverage =
    averages && item
      ? DIMENSIONS.map((d) => ({
          label: d.label,
          value: averages.dims[d.key as string],
          max: d.max,
        }))
      : [];

  return (
    <div>
      <StepIndicator active="candidates" ideaId={params.id} />
      {error && <div className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {!item && !error && <Loading message="加载项目详情..." />}
      {item && (
        <article className="space-y-4">
          <header className="flex items-start justify-between">
            <div>
              <h1 className="text-2xl font-semibold text-slate-900">{item.project.name}</h1>
              <p className="mt-1 text-sm text-slate-600">{item.project.description}</p>
              <a
                className="mt-2 inline-block text-sm text-brand"
                href={item.project.url}
                target="_blank"
                rel="noreferrer"
              >
                {item.project.url}
              </a>
            </div>
            <div className="text-right">
              <div className="rounded-md bg-brand px-3 py-1 text-sm font-semibold text-white">
                {Math.round(item.score.total_score)} / 100
              </div>
              <div className="mt-2 text-xs text-slate-500">{item.score.recommendation}</div>
              {averages && (
                <div className="mt-1 text-[11px] text-slate-400">
                  平均分 {averages.total.toFixed(1)}
                </div>
              )}
            </div>
          </header>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">项目概览</h2>
            <ul className="grid grid-cols-2 gap-2 text-sm text-slate-700">
              <li>Stars：{item.project.stars}</li>
              <li>Forks：{item.project.forks}</li>
              <li>License：{item.project.license || "未知"}</li>
              <li>主要语言：{item.project.primary_language || "—"}</li>
              <li>最近更新：{item.project.last_updated_at?.slice(0, 10) || "—"}</li>
              <li>Dockerfile：{item.project.has_dockerfile ? "是" : "否"}</li>
              <li>docker-compose：{item.project.has_compose ? "是" : "否"}</li>
              <li>在线 Demo：{item.project.has_demo ? "是" : "未检测"}</li>
              <li>README 完整度：{item.project.readme_quality}</li>
              <li>Issue 活跃度：{item.project.issue_activity}</li>
            </ul>
          </section>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">README 摘要</h2>
            {item.project.readme_summary ? (
              <Markdown source={item.project.readme_summary} />
            ) : (
              <p className="text-sm text-slate-500">（未抓取到 README）</p>
            )}
          </section>

          <section className="card">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-sm font-semibold">8 维度评分</h2>
              <div className="flex items-center gap-3 text-[11px] text-slate-500">
                <span className="flex items-center gap-1">
                  <span className="inline-block h-2 w-3 rounded-sm bg-brand"></span> 当前项目
                </span>
                <span className="flex items-center gap-1">
                  <span className="inline-block h-2 w-3 rounded-sm bg-amber-400"></span> 候选平均
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 items-center gap-4 md:grid-cols-2">
              <div className="flex justify-center">
                <RadarOverlay current={radarCurrent} average={radarAverage} />
              </div>
              <table className="w-full text-sm">
                <thead className="text-xs text-slate-400">
                  <tr>
                    <th className="text-left">维度</th>
                    <th className="text-right">当前</th>
                    <th className="text-right">平均</th>
                  </tr>
                </thead>
                <tbody>
                  {DIMENSIONS.map((d) => {
                    const cur = Number(item.score[d.key]) || 0;
                    const avg = averages ? averages.dims[d.key as string] : 0;
                    const better = cur >= avg;
                    return (
                      <tr key={d.key as string} className="border-b border-slate-100 last:border-0">
                        <td className="py-1 text-slate-600">
                          {d.label} <span className="text-slate-400">({d.max})</span>
                        </td>
                        <td
                          className={`py-1 text-right font-mono ${
                            better ? "text-emerald-600" : "text-slate-800"
                          }`}
                        >
                          {cur.toFixed(2)}
                        </td>
                        <td className="py-1 text-right font-mono text-slate-400">
                          {avg.toFixed(2)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card">
            <h2 className="mb-2 text-sm font-semibold">推荐原因</h2>
            {item.score.reasons.length > 0 ? (
              <ul className="list-disc pl-5 text-sm text-slate-700">
                {item.score.reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">无</p>
            )}
          </section>

          {item.score.risks.length > 0 && (
            <section className="card">
              <h2 className="mb-2 text-sm font-semibold text-rose-700">风险</h2>
              <ul className="list-disc pl-5 text-sm text-rose-700">
                {item.score.risks.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </section>
          )}

          <div className="flex flex-wrap gap-2">
            <Link
              className="btn-primary"
              href={`/ideas/${params.id}/refine?project=${item.project.id}&path=fork_and_customize`}
            >
              基于它二开
            </Link>
            <Link
              className="btn-secondary"
              href={`/ideas/${params.id}/refine?project=${item.project.id}&path=try_directly`}
            >
              试用部署
            </Link>
          </div>
        </article>
      )}
    </div>
  );
}

function RadarOverlay({
  current,
  average,
}: {
  current: { label: string; value: number; max: number }[];
  average: { label: string; value: number; max: number }[];
}) {
  const size = 320;
  const cx = size / 2;
  const cy = size / 2;
  const r = size / 2 - 36;
  const n = current.length;
  if (n === 0) return null;

  const angle = (i: number) => (Math.PI * 2 * i) / n - Math.PI / 2;
  const grid = [0.25, 0.5, 0.75, 1].map((scale, gi) => {
    const points = current
      .map((_, i) => {
        const a = angle(i);
        return `${cx + Math.cos(a) * r * scale},${cy + Math.sin(a) * r * scale}`;
      })
      .join(" ");
    return <polygon key={gi} points={points} fill="none" stroke="#e2e8f0" strokeWidth={1} />;
  });
  const axes = current.map((_, i) => {
    const a = angle(i);
    return (
      <line
        key={i}
        x1={cx}
        y1={cy}
        x2={cx + Math.cos(a) * r}
        y2={cy + Math.sin(a) * r}
        stroke="#e2e8f0"
        strokeWidth={1}
      />
    );
  });

  const buildPolygon = (
    dims: { value: number; max: number }[],
    fill: string,
    stroke: string
  ) => {
    const pts = dims
      .map((d, i) => {
        const a = angle(i);
        const ratio = d.max > 0 ? Math.max(0, Math.min(1, d.value / d.max)) : 0;
        return `${cx + Math.cos(a) * r * ratio},${cy + Math.sin(a) * r * ratio}`;
      })
      .join(" ");
    return <polygon points={pts} fill={fill} stroke={stroke} strokeWidth={1.5} />;
  };

  const labels = current.map((d, i) => {
    const a = angle(i);
    const lx = cx + Math.cos(a) * (r + 18);
    const ly = cy + Math.sin(a) * (r + 18);
    const anchor =
      Math.cos(a) > 0.3 ? "start" : Math.cos(a) < -0.3 ? "end" : "middle";
    return (
      <text
        key={i}
        x={lx}
        y={ly}
        textAnchor={anchor}
        dominantBaseline="middle"
        fontSize={11}
        fill="#475569"
      >
        {d.label}
      </text>
    );
  });

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {grid}
      {axes}
      {average.length > 0 && buildPolygon(average, "rgba(245, 158, 11, 0.15)", "#f59e0b")}
      {buildPolygon(current, "rgba(30, 58, 138, 0.20)", "#1e3a8a")}
      {labels}
    </svg>
  );
}
