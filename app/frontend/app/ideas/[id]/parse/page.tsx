"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import StepIndicator from "@/components/StepIndicator";
import RequirementEditor from "@/components/RequirementEditor";
import Loading from "@/components/Loading";
import { api } from "@/lib/api";
import type { ParsedRequirement } from "@/lib/types";

export default function ParsePage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [parsed, setParsed] = useState<ParsedRequirement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        // 1. Try to load an existing parsed requirement first
        try {
          const existing = await api.getParsedRequirement(params.id);
          if (!cancelled) setParsed(existing);
          return;
        } catch {
          // Not parsed yet, fall through to POST /parse
        }
        const res = await api.parseIdea(params.id);
        if (!cancelled) setParsed(res);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "解析失败");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id]);

  const confirm = async () => {
    if (!parsed) return;
    setSubmitting(true);
    try {
      await api.updateParsed(params.id, parsed);
      const job = await api.startSearch(params.id);
      router.push(`/ideas/${params.id}/candidates?job=${job.job_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "搜索启动失败");
      setSubmitting(false);
    }
  };

  return (
    <div>
      <StepIndicator active="parse" ideaId={params.id} />
      <h1 className="mb-2 text-xl font-semibold text-slate-900">确认系统理解</h1>
      <p className="mb-6 text-sm text-slate-600">
        这是 AI 解析出的结构化需求和英文搜索关键词。可编辑后再去搜索开源项目。
      </p>

      {error && <div className="mb-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {!parsed && !error && <Loading message="正在解析想法..." />}

      {parsed && (
        <>
          <RequirementEditor initial={parsed} onChange={setParsed} />
          <div className="mt-6 flex justify-end">
            <button
              type="button"
              onClick={confirm}
              disabled={submitting}
              className="btn-primary"
            >
              {submitting ? "启动搜索..." : "确认搜索开源项目"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
