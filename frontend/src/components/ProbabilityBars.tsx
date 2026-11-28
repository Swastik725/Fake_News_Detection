export function ProbabilityBars({
  probReal,
  probFake,
}: {
  probReal: number;
  probFake: number;
}) {
  const rows = [
    { label: "Real", value: probReal, color: "bg-real" },
    { label: "Fake", value: probFake, color: "bg-fake" },
  ];

  return (
    <div className="flex flex-col gap-3">
      {rows.map((row) => (
        <div key={row.label} className="flex items-center gap-3">
          <span className="w-10 shrink-0 text-xs font-medium text-muted">{row.label}</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-surface-raised">
            <div
              className={`h-full rounded-full ${row.color} transition-[width] duration-700 ease-out`}
              style={{ width: `${Math.max(row.value * 100, 2)}%` }}
            />
          </div>
          <span className="w-12 shrink-0 text-right font-mono text-xs text-foreground">
            {(row.value * 100).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
