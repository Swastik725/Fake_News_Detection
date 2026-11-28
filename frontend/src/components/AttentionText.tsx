export function AttentionText({
  tokens,
  attention,
}: {
  tokens: string[];
  attention: number[];
}) {
  const max = Math.max(...attention, 1e-8);

  return (
    <p className="text-[0.95rem] leading-[2.1] text-foreground/90">
      {tokens.map((tok, i) => {
        const intensity = Math.min(attention[i] / max, 1);
        const alpha = 0.12 + 0.68 * intensity;
        return (
          <span
            key={i}
            className="rounded px-[2px] py-[1px]"
            style={{ backgroundColor: `rgba(139, 124, 246, ${alpha.toFixed(3)})` }}
          >
            {tok}{" "}
          </span>
        );
      })}
    </p>
  );
}
