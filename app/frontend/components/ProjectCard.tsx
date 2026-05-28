"use client";

import Link from "next/link";
import type { ScoredProject } from "@/lib/types";

const RECO_COLOR: Record<string, string> = {
  "推荐直接试用": "bg-emerald-100 text-emerald-800",
  "推荐二次开发": "bg-blue-100 text-blue-800",
  "可参考但不建议直接使用": "bg-amber-100 text-amber-800",
  "不建议使用": "bg-rose-100 text-rose-800",
};

export default function ProjectCard({
  ideaId,
  item,
}: {
  ideaId: string;
  item: ScoredProject;
}) {
  const { project, score } = item;
  const recoClass = RECO_COLOR[score.recommendation] || "bg-slate-100 text-slate-700";

  return (
    <article className="card flex flex-col gap-3">
      <header className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{project.name}</h3>
          <p className="mt-1 text-sm text-slate-600">{project.description || "（无描述）"}</p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <span className="rounded-md bg-brand px-2 py-1 text-xs font-medium text-white">
            {Math.round(score.total_score)} / 100
          </span>
          <span className={`rounded-md px-2 py-1 text-xs ${recoClass}`}>{score.recommendation}</span>
        </div>
      </header>

      <div className="flex flex-wrap gap-2 text-xs text-slate-600">
        <span>★ {project.stars}</span>
        <span>Forks {project.forks}</span>
        {project.last_updated_at && <span>更新 {project.last_updated_at.slice(0, 10)}</span>}
        <span>{project.license || "License 未知"}</span>
        <span>{project.has_dockerfile ? "Dockerfile ✓" : "Dockerfile ✗"}</span>
        <span>{project.has_compose ? "Compose ✓" : "Compose ✗"}</span>
        {project.primary_language && <span>{project.primary_language}</span>}
      </div>

      {project.tech_stack.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {project.tech_stack.slice(0, 8).map((t) => (
            <span key={t} className="chip">
              {t}
            </span>
          ))}
        </div>
      )}

      {score.reasons.length > 0 && (
        <div className="text-xs text-slate-700">
          <div className="mb-1 font-medium text-slate-800">推荐原因</div>
          <ul className="list-disc pl-5">
            {score.reasons.slice(0, 3).map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}

      {score.risks.length > 0 && (
        <div className="text-xs text-rose-700">
          <div className="mb-1 font-medium">主要风险</div>
          <ul className="list-disc pl-5">
            {score.risks.slice(0, 3).map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}

      <footer className="mt-1 flex flex-wrap gap-2">
        <a className="btn-secondary" href={project.url} target="_blank" rel="noreferrer">
          查看项目
        </a>
        <Link className="btn-secondary" href={`/ideas/${ideaId}/projects/${project.id}`}>
          查看详情
        </Link>
        <Link
          className="btn-secondary"
          href={`/ideas/${ideaId}/refine?project=${project.id}&path=fork_and_customize`}
        >
          基于它二开
        </Link>
        <Link
          className="btn-secondary"
          href={`/ideas/${ideaId}/refine?project=${project.id}&path=try_directly`}
        >
          试用部署
        </Link>
      </footer>
    </article>
  );
}
