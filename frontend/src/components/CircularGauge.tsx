import React from 'react';
import { motion } from 'framer-motion';

interface CircularGaugeProps {
  score: number;
  label?: string;
  size?: number;
}

function scoreColor(score: number): string {
  if (score >= 75) return 'var(--color-risk-critical)';
  if (score >= 50) return 'var(--color-risk-high)';
  if (score >= 25) return 'var(--color-risk-medium)';
  return 'var(--color-risk-low)';
}

export const CircularGauge: React.FC<CircularGaugeProps> = ({
  score,
  label = 'Risk Score',
  size = 152,
}) => {
  const clamped = Math.max(0, Math.min(100, score));
  const strokeWidth = 11;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const targetOffset = circumference - (clamped / 100) * circumference;
  const color = scoreColor(clamped);

  return (
    <div className="gauge-wrap" aria-label={`${label}: ${clamped} out of 100`}>
      <svg width={size} height={size} className="gauge-svg" role="img" aria-hidden="true">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--color-bg-elevated)"
          strokeWidth={strokeWidth}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: targetOffset }}
          transition={{ duration: 0.75, ease: 'easeOut' }}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <text x="50%" y="48%" textAnchor="middle" dominantBaseline="central" className="gauge-score-text">
          {Math.round(clamped * 10) / 10}
        </text>
        <text x="50%" y="68%" textAnchor="middle" dominantBaseline="central" className="gauge-sub-text">
          / 100
        </text>
      </svg>
      <span style={{ fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>
        {label}
      </span>
    </div>
  );
};
