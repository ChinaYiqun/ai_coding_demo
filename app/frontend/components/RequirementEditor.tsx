"use client";

import { useState } from "react";
import type { ParsedRequirement } from "@/lib/types";

const FIELDS: Array<{ key: keyof ParsedRequirement; label: string }> = [
  { key: "product_type", label: "产品类型" },
  { key: "target_users", label: "目标用户" },
  { key: "core_objects", label: "核心对象" },
  { key: "core_features", label: "核心功能" },
  { key: "ai_capabilities", label: "AI 能力" },
  { key: "possible_stack", label: "可能技术栈" },
  { key: "search_keywords", label: "英文搜索关键词" },
  { key: "assumptions", label: "默认假设" },
];

export default function RequirementEditor({
  initial,
  onChange,
}: {
  initial: ParsedRequirement;
  onChange: (next: ParsedRequirement) => void;
}) {
  const [state, setState] = useState<ParsedRequirement>(initial);
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const update = (key: keyof ParsedRequirement, list: string[]) => {
    const next = { ...state, [key]: list } as ParsedRequirement;
    setState(next);
    onChange(next);
  };

  return (
    <div className="space-y-4">
      {FIELDS.map(({ key, label }) => {
        const list = (state[key] as string[]) || [];
        const draft = drafts[key as string] ?? "";
        return (
          <section key={key as string} className="card">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-800">{label}</h3>
              <span className="text-xs text-slate-400">{list.length} 项</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {list.map((item, idx) => (
                <span key={`${item}-${idx}`} className="chip">
                  {item}
                  <button
                    type="button"
                    aria-label="remove"
                    onClick={() => update(key, list.filter((_, i) => i !== idx))}
                    className="ml-1 text-slate-400 hover:text-rose-600"
                  >
                    ×
                  </button>
                </span>
              ))}
              <span className="flex items-center gap-1">
                <input
                  className="rounded-md border border-slate-300 px-2 py-1 text-xs focus:border-brand focus:outline-none"
                  placeholder="新增..."
                  value={draft}
                  onChange={(e) => setDrafts({ ...drafts, [key as string]: e.target.value })}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && draft.trim()) {
                      e.preventDefault();
                      update(key, [...list, draft.trim()]);
                      setDrafts({ ...drafts, [key as string]: "" });
                    }
                  }}
                />
              </span>
            </div>
          </section>
        );
      })}
    </div>
  );
}
