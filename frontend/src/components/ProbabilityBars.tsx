export function ProbabilityBars({
  probReal,
  probFake,
}: {
  probReal: number;
  probFake: number;
}) {
  const rows = [
    { label: "Real", value: probReal, color: "var(--success)" },
    { label: "Fake", value: probFake, color: "var(--danger)" },
  ];

  return (
    <div className="flex flex-col gap-2.5">
      {rows.map((row) => (
        <div key={row.label} className="flex items-center gap-3">
          <span className="w-10 shrink-0 text-xs font-medium text-muted">{row.label}</span>
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-2">
            <div
              className="h-full rounded-full transition-[width] duration-500 ease-out"
              style={{ width: `${Math.max(row.value * 100, 1.5)}%`, backgroundColor: row.color }}
            />
          </div>
          <span className="w-12 shrink-0 text-right font-mono text-xs tabular-nums text-ink">
            {(row.value * 100).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
