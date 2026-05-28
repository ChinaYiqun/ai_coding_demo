export default function RiskBanner({ items }: { items: string[] }) {
  if (!items?.length) return null;
  return (
    <div className="rounded-lg border-l-4 border-amber-400 bg-amber-50 p-4 text-sm text-amber-900">
      <div className="mb-1 font-medium">风险提示</div>
      <ul className="list-disc space-y-1 pl-5">
        {items.map((it, i) => (
          <li key={i}>{it}</li>
        ))}
      </ul>
    </div>
  );
}
