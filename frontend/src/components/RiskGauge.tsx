import type { Verdict } from "../api";

// A circular progress ring showing the risk percentage.
export function RiskGauge({ probability, verdict }: { probability: number; verdict: Verdict }) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const percent = Math.round(probability * 100);
  const offset = circumference * (1 - probability);

  return (
    <div className={`gauge ${verdict}`} role="img" aria-label={`Risk ${percent} percent`}>
      <svg viewBox="0 0 120 120" width="132" height="132">
        <circle className="gauge-track" cx="60" cy="60" r={radius} />
        <circle
          className="gauge-value"
          cx="60"
          cy="60"
          r={radius}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 60 60)"
        />
      </svg>
      <div className="gauge-label">
        <span className="gauge-number">{percent}%</span>
        <span className="gauge-caption">risk</span>
      </div>
    </div>
  );
}
