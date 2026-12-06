import React from 'react';
import { Line, LineChart, ResponsiveContainer, YAxis } from 'recharts';

interface SparklineProps {
  scores: number[];
}

export const Sparkline: React.FC<SparklineProps> = ({ scores }) => {
  if (!scores || scores.length === 0) return null;
  const series = scores.length === 1 ? [scores[0], scores[0]] : scores;
  const data = series.map((value, idx) => ({ idx, value }));
  const delta = series[series.length - 1] - series[0];
  const stroke = delta <= -2 ? '#10b981' : delta >= 2 ? '#f43f5e' : '#38bdf8';

  return (
    <div className="sparkline-box" aria-hidden="true">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <YAxis domain={[0, 100]} hide />
          <Line
            type="monotone"
            dataKey="value"
            stroke={stroke}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
