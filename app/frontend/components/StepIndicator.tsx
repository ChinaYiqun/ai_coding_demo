"use client";

import Link from "next/link";

const STEPS = [
  { key: "input", label: "输入想法", path: "/" },
  { key: "parse", label: "解析需求", path: (id: string) => `/ideas/${id}/parse` },
  { key: "candidates", label: "候选项目", path: (id: string) => `/ideas/${id}/candidates` },
  { key: "decision", label: "决策", path: (id: string) => `/ideas/${id}/decision` },
  { key: "refine", label: "完善需求", path: (id: string) => `/ideas/${id}/refine` },
  { key: "deploy", label: "Docker 部署", path: (id: string) => `/ideas/${id}/deploy` },
];

export default function StepIndicator({ active, ideaId }: { active: string; ideaId?: string }) {
  const activeIndex = STEPS.findIndex((s) => s.key === active);

  return (
    <ol className="mb-8 flex flex-wrap gap-2 text-xs text-slate-600">
      {STEPS.map((s, i) => {
        const isActive = s.key === active;
        const isCompleted = i < activeIndex;
        const isClickable = isCompleted && ideaId;
        const href = typeof s.path === "function" && ideaId ? s.path(ideaId) : s.path;

        const content = (
          <span
            className={
              isActive
                ? "rounded-full bg-brand px-3 py-1 font-medium text-white"
                : isCompleted
                ? "rounded-full border border-brand bg-brand/10 px-3 py-1 text-brand"
                : "rounded-full border border-slate-300 bg-white px-3 py-1"
            }
          >
            {i + 1}. {s.label}
          </span>
        );

        return (
          <li key={s.key}>
            {isClickable ? (
              <Link href={href} className="no-underline hover:opacity-80">
                {content}
              </Link>
            ) : (
              content
            )}
          </li>
        );
      })}
    </ol>
  );
}
