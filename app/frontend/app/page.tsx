"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

const STACK_CHOICES = [
  "Next.js",
  "Node.js/Express",
  "Python FastAPI",
  "Django",
  "PostgreSQL",
  "MongoDB",
  "Supabase",
  "Redis",
  "Nginx",
];

const EXAMPLES = [
  "我想做一个 AI 会议纪要工具，支持上传录音、自动转写、总结重点、多人共享。",
  "我想找一个开源 AI Chatbot，最好是 Next.js + Supabase，可以加自己的 RAG 功能。",
  "我想做一个开源的 AI 简历优化工具，用户上传简历，系统根据岗位 JD 给修改建议，还能导出 PDF。",
];

export default function HomePage() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [stack, setStack] = useState<string[]>([]);
  const [preferOpenSource, setPreferOpenSource] = useState(true);
  const [needDocker, setNeedDocker] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [polishing, setPolishing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [polishHint, setPolishHint] = useState<string | null>(null);

  const toggleStack = (s: string) => {
    setStack((cur) => (cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s]));
  };

  const handlePolish = async () => {
    setPolishing(true);
    setError(null);
    setPolishHint(null);
    try {
      const res = await api.polishIdea(text);
      setText(res.text);
      setPolishHint(res.action === "generated" ? "✨ 已为你生成一个想法" : "✨ 已为你润色想法");
    } catch (e) {
      setError(e instanceof Error ? e.message : "AI 助手不可用");
    } finally {
      setPolishing(false);
    }
  };

  const submit = async () => {
    if (text.trim().length < 8) {
      setError("请描述得更具体一些（至少 8 个字符），可以点击魔法棒让 AI 帮你润色");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const idea = await api.createIdea({
        idea_text: text.trim(),
        preferred_stack: stack,
        prefer_open_source: preferOpenSource,
        need_docker: needDocker,
      });
      router.push(`/ideas/${idea.idea_id}/parse`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "提交失败");
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <section>
        <h1 className="text-2xl font-semibold text-slate-900">先评估，再开发</h1>
        <p className="mt-2 text-slate-600">
          描述你的产品想法。系统会先在 GitHub 找相似开源项目，做评分和推荐，再帮你完善需求、生成 Docker 部署方案。
        </p>
      </section>

      <section className="card space-y-4">
        <div className="relative">
          <textarea
            rows={6}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setPolishHint(null);
            }}
            placeholder="描述你想做的产品，或点击右下角的魔法棒让 AI 帮你生成/润色..."
            className="w-full resize-y rounded-lg border border-slate-300 p-3 pb-12 text-sm focus:border-brand focus:outline-none"
          />
          <button
            type="button"
            onClick={handlePolish}
            disabled={polishing}
            title={text.trim().length < 5 ? "AI 帮你生成一个想法" : "AI 帮你润色这个想法"}
            className="absolute bottom-3 right-3 flex items-center gap-1 rounded-full border border-brand bg-white px-3 py-1.5 text-xs text-brand transition hover:bg-brand hover:text-white disabled:opacity-50"
          >
            {polishing ? (
              <>
                <svg className="h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" opacity="0.3" />
                  <path d="M12 2a10 10 0 0110 10" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
                </svg>
                生成中...
              </>
            ) : (
              <>
                <span className="text-base">🪄</span>
                {text.trim().length < 5 ? "AI 生成想法" : "AI 润色"}
              </>
            )}
          </button>
        </div>

        {polishHint && <div className="text-xs text-emerald-600">{polishHint}</div>}

        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setText(ex)}
              className="rounded-md border border-slate-300 bg-slate-50 px-3 py-1 text-xs text-slate-700 hover:bg-slate-100"
            >
              示例 {i + 1}
            </button>
          ))}
        </div>

        <div>
          <div className="mb-2 text-sm font-medium text-slate-700">技术栈偏好</div>
          <div className="flex flex-wrap gap-2">
            {STACK_CHOICES.map((s) => {
              const active = stack.includes(s);
              return (
                <button
                  key={s}
                  type="button"
                  onClick={() => toggleStack(s)}
                  className={
                    active
                      ? "rounded-full bg-brand px-3 py-1 text-xs text-white"
                      : "rounded-full border border-slate-300 bg-white px-3 py-1 text-xs text-slate-600 hover:bg-slate-100"
                  }
                >
                  {s}
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={preferOpenSource}
              onChange={(e) => setPreferOpenSource(e.target.checked)}
            />
            优先开源项目
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={needDocker}
              onChange={(e) => setNeedDocker(e.target.checked)}
            />
            需要 Docker 部署
          </label>
        </div>

        {error && <div className="text-sm text-rose-600">{error}</div>}

        <div className="flex justify-end">
          <button
            type="button"
            disabled={submitting}
            onClick={submit}
            className="btn-primary"
          >
            {submitting ? "提交中..." : "下一步：解析需求"}
          </button>
        </div>
      </section>
    </div>
  );
}
