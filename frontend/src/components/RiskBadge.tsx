import React from 'react';
import {
  ShieldCheck,
  AlertCircle,
  AlertTriangle,
  OctagonAlert,
  HelpCircle,
  Info
} from 'lucide-react';

type BadgeVariant =
  | 'LOW'
  | 'MEDIUM'
  | 'HIGH'
  | 'CRITICAL'
  | 'INSUFFICIENT_EVIDENCE'
  | 'NEUTRAL'
  | 'INFO';

interface RiskBadgeProps {
  level: string;
  label?: string;
  title?: string;
}

const ICONS: Record<BadgeVariant, React.FC<{ size?: number; 'aria-hidden'?: boolean }>> = {
  LOW: ShieldCheck,
  MEDIUM: AlertCircle,
  HIGH: AlertTriangle,
  CRITICAL: OctagonAlert,
  INSUFFICIENT_EVIDENCE: HelpCircle,
  NEUTRAL: Info,
  INFO: Info,
};

export const RiskBadge: React.FC<RiskBadgeProps> = ({ level, label, title }) => {
  const normalized = (level || 'NEUTRAL').toUpperCase();
  const classVariant: BadgeVariant = (normalized in ICONS ? normalized : 'NEUTRAL') as BadgeVariant;
  const Icon = ICONS[classVariant];

  return (
    <span className={`risk-badge ${classVariant}`} title={title}>
      <Icon size={12} aria-hidden={true} />
      <span>{label ?? normalized}</span>
    </span>
  );
};
