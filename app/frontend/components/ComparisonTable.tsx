import type { ScoredProject } from "@/lib/types";

export default function ComparisonTable({ items }: { items: ScoredProject[] }) {
  if (items.length === 0) return null;
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase tracking-wider text-slate-500">
          <tr>
            <th className="px-3 py-2">项目</th>
            <th className="px-3 py-2">总分</th>
            <th className="px-3 py-2">License</th>
            <th className="px-3 py-2">Stars</th>
            <th className="px-3 py-2">Docker</th>
            <th className="px-3 py-2">技术栈</th>
            <th className="px-3 py-2">推荐</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((it) => (
            <tr key={it.project.id}>
              <td className="px-3 py-2 font-medium text-slate-800">{it.project.name}</td>
              <td className="px-3 py-2">{Math.round(it.score.total_score)}</td>
              <td className="px-3 py-2">{it.project.license || "未知"}</td>
              <td className="px-3 py-2">{it.project.stars}</td>
              <td className="px-3 py-2">
                {it.project.has_dockerfile ? "Dockerfile" : ""}
                {it.project.has_dockerfile && it.project.has_compose ? " + " : ""}
                {it.project.has_compose ? "Compose" : ""}
                {!it.project.has_dockerfile && !it.project.has_compose ? "—" : ""}
              </td>
              <td className="px-3 py-2 text-xs text-slate-600">
                {it.project.tech_stack.slice(0, 4).join(", ") || "—"}
              </td>
              <td className="px-3 py-2 text-xs">{it.score.recommendation}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
