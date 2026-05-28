"use client";

type Dim = { label: string; value: number; max: number };

export default function ScoreRadar({
  dims,
  size = 320,
}: {
  dims: Dim[];
  size?: number;
}) {
  const cx = size / 2;
  const cy = size / 2;
  const r = size / 2 - 36;
  const n = dims.length;

  const angle = (i: number) => (Math.PI * 2 * i) / n - Math.PI / 2;

  const grid = [0.25, 0.5, 0.75, 1].map((scale, gi) => {
    const points = dims
      .map((_, i) => {
        const a = angle(i);
        return `${cx + Math.cos(a) * r * scale},${cy + Math.sin(a) * r * scale}`;
      })
      .join(" ");
    return (
      <polygon
        key={gi}
        points={points}
        fill="none"
        stroke="#e2e8f0"
        strokeWidth={1}
      />
    );
  });

  const axes = dims.map((_, i) => {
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

  const dataPoints = dims.map((d, i) => {
    const a = angle(i);
    const ratio = d.max > 0 ? Math.max(0, Math.min(1, d.value / d.max)) : 0;
    return { x: cx + Math.cos(a) * r * ratio, y: cy + Math.sin(a) * r * ratio, ratio };
  });
  const polyPoints = dataPoints.map((p) => `${p.x},${p.y}`).join(" ");

  const labels = dims.map((d, i) => {
    const a = angle(i);
    const lx = cx + Math.cos(a) * (r + 18);
    const ly = cy + Math.sin(a) * (r + 18);
    const anchor =
      Math.cos(a) > 0.3 ? "start" : Math.cos(a) < -0.3 ? "end" : "middle";
    return (
      <g key={i}>
        <text
          x={lx}
          y={ly}
          textAnchor={anchor}
          dominantBaseline="middle"
          fontSize={11}
          fill="#475569"
        >
          {d.label}
        </text>
        <text
          x={lx}
          y={ly + 12}
          textAnchor={anchor}
          dominantBaseline="middle"
          fontSize={10}
          fill="#94a3b8"
        >
          {d.value.toFixed(1)} / {d.max}
        </text>
      </g>
    );
  });

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {grid}
      {axes}
      <polygon
        points={polyPoints}
        fill="rgba(30, 58, 138, 0.15)"
        stroke="#1e3a8a"
        strokeWidth={1.5}
      />
      {dataPoints.map((p, i) => (
        <circle key={i} cx={p.x} cy={p.y} r={3} fill="#1e3a8a" />
      ))}
      {labels}
    </svg>
  );
}
