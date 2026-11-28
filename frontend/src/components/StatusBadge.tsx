export function StatusBadge({ label }: { label: "FAKE" | "REAL" }) {
  const isReal = label === "REAL";
  return (
    <span
      className="inline-flex items-center gap-2 rounded-full px-3 py-1 text-sm font-medium"
      style={{
        backgroundColor: isReal ? "var(--success-soft)" : "var(--danger-soft)",
        color: isReal ? "var(--success)" : "var(--danger)",
      }}
    >
      <span
        className="h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: isReal ? "var(--success)" : "var(--danger)" }}
      />
      {label}
    </span>
  );
}
