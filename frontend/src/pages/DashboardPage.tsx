import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip
} from 'recharts';
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  FileCheck,
  FileCode2,
  GitCommitHorizontal,
  GitCompareArrows,
  Plus,
  RefreshCw,
  Users,
  CheckCircle2,
  Info
} from 'lucide-react';
import { FixPriorityItem, RepositoryDetail, RiskFingerprint } from '../types';
import { CircularGauge } from '../components/CircularGauge';
import { AnalysisStepper } from '../components/AnalysisStepper';
import { RiskBadge } from '../components/RiskBadge';
import { ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface DashboardPageProps {
  repo: RepositoryDetail | null;
  fingerprint: RiskFingerprint | null;
  fixPriorities: FixPriorityItem[];
  isRepoLoading: boolean;
  isSubmitting: boolean;
  repoError: string | null;
  outcomeBanner: { outcome: string | null; message: string | null };
  onAnalyzeAgain: (url: string, force?: boolean) => void;
  onNewRepo?: () => void;
  onRetry: () => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  repo,
  fingerprint,
  fixPriorities,
  isRepoLoading,
  isSubmitting,
  repoError,
  outcomeBanner,
  onAnalyzeAgain,
  onNewRepo,
  onRetry,
}) => {
  const navigate = useNavigate();

  if (isRepoLoading && !repo) return <PageSkeleton cards={4} />;
  if (repoError && !repo) return <ErrorState message={repoError} onRetry={onRetry} />;
  if (!repo) {
    return (
      <ErrorState
        title="Repository not found"
        message="This repository record could not be located."
        onRetry={() => navigate('/')}
      />
    );
  }

  if (repo.status === 'pending' || repo.status === 'analyzing') {
    return (
      <div className="page-stack">
        <div className="flex-between">
          <div>
            <div className="page-eyebrow">Live Analysis</div>
            <h1 className="page-title">
              Analyzing {repo.owner}/{repo.name}
            </h1>
            <p className="page-subtitle">
              Cloning up to 500 commits, parsing AST complexity, checking tests, and computing multi-signal risk scores.
            </p>
          </div>
          <button
            type="button"
            onClick={() => (onNewRepo ? onNewRepo() : navigate('/'))}
            className="btn btn-outline"
          >
            <Plus size={15} aria-hidden="true" />
            <span>New Repo</span>
          </button>
        </div>
        <AnalysisStepper stage={repo.progress_stage} percent={repo.progress_percent} />
        <PageSkeleton cards={3} />
      </div>
    );
  }

  if (repo.status === 'failed') {
    return (
      <ErrorState
        title={`Analysis failed for ${repo.owner}/${repo.name}`}
        message={repo.error_message || 'The repository could not be analyzed.'}
        onRetry={() => onAnalyzeAgain(repo.url, true)}
      />
    );
  }

  const radarData = fingerprint
    ? Object.values(fingerprint.dimensions).map((d) => ({
        dimension: d.name.replace(' Risk', ''),
        score: d.score,
        fullMark: 100,
      }))
    : [];

  const score = repo.overall_risk_score ?? fingerprint?.overall_score ?? 0;
  const level = repo.overall_risk_level ?? fingerprint?.overall_level ?? 'LOW';
  const shortSha = repo.latest_commit_sha ? repo.latest_commit_sha.slice(0, 7) : 'N/A';

  const bannerMessage = outcomeBanner.message || repo.outcome_message;
  const bannerOutcome = outcomeBanner.outcome || repo.analysis_outcome;

  return (
    <motion.div
      className="page-stack"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header & Action Buttons */}
      <div className="flex-between">
        <div>
          <div className="page-eyebrow">Repository Dashboard</div>
          <h1 className="page-title">
            {repo.owner}/{repo.name}
          </h1>
          <p className="page-subtitle">
            Multi-signal health overview across code structure, git history, test protection, and contracts.
          </p>
        </div>

        <div className="flex-row">
          <button
            type="button"
            onClick={() => (onNewRepo ? onNewRepo() : navigate('/'))}
            className="btn btn-outline"
          >
            <Plus size={15} aria-hidden="true" />
            <span>New Repo</span>
          </button>
          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => onAnalyzeAgain(repo.url, false)}
            className="btn btn-secondary"
          >
            <RefreshCw size={15} className={isSubmitting ? 'spin-icon' : ''} aria-hidden="true" />
            <span>Analyze again</span>
          </button>
          <button
            type="button"
            onClick={() => navigate(`/repo/${repo.id}/compare`)}
            className="btn btn-primary"
          >
            <GitCompareArrows size={15} aria-hidden="true" />
            <span>Compare{repo.snapshot_count >= 2 ? ` (${repo.snapshot_count})` : ''}</span>
          </button>
        </div>
      </div>

      {/* Outcome Banner (Baseline saved / Unchanged HEAD / Comparison ready) */}
      {bannerMessage && (
        <div
          className={`card flex-between ${
            bannerOutcome === 'unchanged_head'
              ? 'card-warning-left'
              : bannerOutcome === 'comparison_ready'
                ? 'card-success-left'
                : 'card-accent-left'
          }`}
          role="status"
        >
          <div className="flex-row">
            {bannerOutcome === 'unchanged_head' ? (
              <Info size={18} color="var(--color-risk-medium)" aria-hidden="true" />
            ) : (
              <CheckCircle2 size={18} color="var(--color-risk-low)" aria-hidden="true" />
            )}
            <span style={{ fontSize: 'var(--text-base)', fontWeight: 500 }}>{bannerMessage}</span>
          </div>

          <div className="flex-row">
            {bannerOutcome === 'unchanged_head' && (
              <button
                type="button"
                disabled={isSubmitting}
                onClick={() => onAnalyzeAgain(repo.url, true)}
                className="btn btn-outline btn-sm"
              >
                Force re-analyze
              </button>
            )}
            {repo.snapshot_count >= 2 && (
              <button
                type="button"
                onClick={() => navigate(`/repo/${repo.id}/compare`)}
                className="btn btn-primary btn-sm"
              >
                <span>Open Comparison</span>
                <ArrowRight size={14} aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
      )}

      {/* Gauge + 7-Dimension Radar Chart */}
      <div className="grid-dashboard-top">
        <div className="card flex-col-md" style={{ alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
          <CircularGauge score={score} label="Overall Repository Risk" size={164} />
          <div className="flex-row" style={{ justifyContent: 'center' }}>
            <RiskBadge level={level} />
            {fingerprint && <RiskBadge level={fingerprint.confidence} label={fingerprint.confidence} />}
          </div>
          {fingerprint?.summary && (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
              {fingerprint.summary}
            </p>
          )}
        </div>

        <div className="card flex-col-sm">
          <div className="flex-between">
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
              7-Dimension Risk Radar
            </h2>
            <TermPopover
              term="Risk Fingerprint"
              explanation="Combines 7 weighted signals: Structural (18%), Defect (20%), Technical Debt (14%), Test (20%), Change Volatility (12%), Dependency (8%), and Socio-Technical (8%)."
            />
          </div>
          <div style={{ width: '100%', height: '270px' }}>
            {radarData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radarData} cx="50%" cy="50%" outerRadius="72%">
                  <PolarGrid stroke="var(--color-border-strong)" />
                  <PolarAngleAxis dataKey="dimension" tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
                  <PolarRadiusAxis domain={[0, 100]} tick={{ fill: 'var(--color-text-muted)', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--color-bg-card-solid)',
                      border: '1px solid var(--color-border-strong)',
                      borderRadius: '8px',
                      color: 'var(--color-text-primary)',
                    }}
                  />
                  <Radar
                    name="Risk Score"
                    dataKey="score"
                    stroke="var(--color-accent)"
                    fill="var(--color-accent)"
                    fillOpacity={0.28}
                  />
                </RadarChart>
              </ResponsiveContainer>
            ) : (
              <PageSkeleton cards={1} />
            )}
          </div>
        </div>
      </div>

      {/* Stat Cards */}
      <section className="grid-auto-sm" aria-label="Repository statistics">
        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <FileCode2 size={14} aria-hidden="true" />
            <span>FILES &amp; LOC</span>
          </div>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginTop: '6px' }}>
            {repo.stats?.total_files ?? 0}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            {(repo.stats?.total_loc ?? 0).toLocaleString()} lines ({repo.stats?.primary_language ?? 'Unknown'})
          </div>
        </div>

        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <GitCommitHorizontal size={14} aria-hidden="true" />
            <span>COMMITS &amp; SHA</span>
          </div>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginTop: '6px' }}>
            {repo.stats?.total_commits ?? 0}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            HEAD: <code className="inline-code-pill">{shortSha}</code>
          </div>
        </div>

        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <Users size={14} aria-hidden="true" />
            <span>CONTRIBUTORS</span>
          </div>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginTop: '6px' }}>
            {repo.stats?.total_contributors ?? 0}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            {repo.ownership_risks_count} single-owner concentration alert(s)
          </div>
        </div>

        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <AlertTriangle size={14} color="var(--color-risk-high)" aria-hidden="true" />
            <span>CRITICAL FIXES NEEDED</span>
          </div>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginTop: '6px' }}>
            {repo.critical_findings_count}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            {repo.high_priority_modules_count} high/critical priority module(s)
          </div>
        </div>

        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <FileCheck size={14} color="var(--color-accent-sky)" aria-hidden="true" />
            <span>DOC &amp; CODE MISMATCHES</span>
          </div>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginTop: '6px' }}>
            {repo.contract_inconsistencies_count}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            Test coverage ratio: {repo.stats?.test_protection_ratio ?? 0}%
          </div>
        </div>

        <div className="card">
          <div className="flex-row" style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
            <Clock size={14} aria-hidden="true" />
            <span>LAST ANALYZED</span>
          </div>
          <div style={{ fontSize: 'var(--text-lg)', fontWeight: 700, marginTop: '8px' }}>
            {repo.analyzed_at ? new Date(repo.analyzed_at).toLocaleString() : 'Pending'}
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
            {repo.snapshot_count} saved snapshot{repo.snapshot_count === 1 ? '' : 's'}
          </div>
        </div>
      </section>

      {/* Top 5 Fix Priorities */}
      <section className="card" aria-labelledby="top-fixes-heading">
        <div className="flex-between" style={{ marginBottom: 'var(--space-4)' }}>
          <div>
            <h2 id="top-fixes-heading" style={{ fontSize: 'var(--text-xl)', fontWeight: 700 }}>
              Top 5 Fix Priorities
            </h2>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
              Highest-leverage source files to refactor or cover with automated tests first.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate(`/repo/${repo.id}/fix-priority`)}
            className="btn btn-outline btn-sm"
          >
            <span>View Full Table</span>
            <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>

        {fixPriorities.length === 0 ? (
          <div style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-md)' }}>
            No high-risk fix priorities flagged for this repository.
          </div>
        ) : (
          <div className="flex-col-sm">
            {fixPriorities.slice(0, 5).map((item) => (
              <div key={item.rank} className="recent-repo-row">
                <div className="flex-row" style={{ flex: 1, minWidth: '220px' }}>
                  <span className="inline-code-pill" style={{ fontWeight: 700 }}>
                    #{item.rank}
                  </span>
                  <code style={{ fontWeight: 600, fontSize: 'var(--text-md)', wordBreak: 'break-all' }}>
                    {item.target_path}
                  </code>
                </div>
                <div className="flex-row">
                  <RiskBadge level={item.priority} label={`${item.priority} (${item.risk_score})`} />
                  {item.risk_reduction_potential !== undefined && (
                    <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-risk-low)', fontWeight: 600 }}>
                      -{item.risk_reduction_potential} pts potential
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </motion.div>
  );
};
