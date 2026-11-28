export function AttentionHighlight({
  tokens,
  attention,
}: {
  tokens: string[];
  attention: number[];
}) {
  const max = Math.max(...attention, 1e-8);

  return (
    <p className="text-[0.9rem] leading-[2rem] text-ink">
      {tokens.map((tok, i) => {
        const intensity = Math.min(attention[i] / max, 1);
        const alpha = 0.08 + 0.42 * intensity;
        return (
          <span
            key={i}
            className="rounded px-[3px] py-[2px]"
            style={{ backgroundColor: `color-mix(in srgb, var(--accent) ${(alpha * 100).toFixed(0)}%, transparent)` }}
          >
            {tok}{" "}
          </span>
        );
      })}
    </p>
  );
}
