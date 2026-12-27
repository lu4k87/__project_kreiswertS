// Ring that fills with a percentage, the number in its middle. Server-safe (no state).
const RADIUS = 42;
const LENGTH = 2 * Math.PI * RADIUS;

export function PercentRing({ percent, label, tone }: { percent: number; label: string; tone: "brand" | "blue" }) {
  return (
    <svg role="img" aria-label={`${label}: ${percent}%`} className="size-20 flex-none" viewBox="0 0 100 100" fill="none">
      <g stroke="currentColor" strokeWidth="8" transform="rotate(-90 50 50)">
        <circle cx="50" cy="50" r={RADIUS} className="text-line" />
        {percent > 0 && (
          <circle cx="50" cy="50" r={RADIUS} strokeLinecap="round" strokeDasharray={LENGTH} strokeDashoffset={LENGTH * (1 - Math.min(percent, 100) / 100)} className={tone === "brand" ? "text-map-park" : "text-blue"} />
        )}
      </g>
      <text x="50" y="50" textAnchor="middle" dominantBaseline="central" fontSize="22" fontWeight="600" fill="currentColor" className="tabular-nums">{percent}%</text>
    </svg>
  );
}
