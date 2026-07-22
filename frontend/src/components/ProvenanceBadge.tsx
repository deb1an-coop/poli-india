import type { Provenance } from "../api/types";

const CONFIDENCE_LABEL: Record<string, string> = {
  official_primary: "Official source (primary)",
  official_secondary: "Official source (secondary)",
  self_declared: "Self-declared (ECI affidavit)",
  seed_demo: "SAMPLE / DEMO DATA -- not a live fetch",
  unverified: "Unverified",
};

export default function ProvenanceBadge({ provenance }: { provenance: Provenance[] }) {
  if (provenance.length === 0) {
    return <span className="provenance-badge provenance-badge--none">no source recorded</span>;
  }
  return (
    <div className="provenance-list">
      {provenance.map((p, i) => (
        <a
          key={i}
          className={`provenance-badge provenance-badge--${p.confidence}`}
          href={p.source_url}
          target="_blank"
          rel="noreferrer"
          title={p.notes ?? undefined}
        >
          {CONFIDENCE_LABEL[p.confidence] ?? p.confidence} · {p.source_name} · fetched{" "}
          {new Date(p.fetched_at).toLocaleDateString()}
        </a>
      ))}
    </div>
  );
}
