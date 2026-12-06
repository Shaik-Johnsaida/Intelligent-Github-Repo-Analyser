import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileCheck,
  Fingerprint,
  GitCompareArrows,
  Info,
  ListOrdered,
  Loader2,
  Network,
  RefreshCw,
  Shield,
  Sparkles,
  TrendingUp,
  Users,
  Zap
} from 'lucide-react';
import { SAMPLE_REPO_GROUPS } from '../config/sampleRepos';
import { api } from '../services/api';
import { RepositoryDetail, RepositorySummary } from '../types';
import { AnalysisStepper } from '../components/AnalysisStepper';
import { RiskBadge } from '../components/RiskBadge';
import { Sparkline } from '../components/Sparkline';
import { ErrorState, PageSkeleton } from '../components/PageStates';

const GITHUB_URL_REGEX = /^https:\/\/github\.com\/[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\/[A-Za-z0-9._-]+?(?:\.git)?\/?$/;

const CORE_FEATURES_GUIDE = [
  {
    number: '1',
    tab: 'change-impact',
    title: 'Change Impact Prediction',
    badge: 'Safety Check',
    icon: Zap,
    whatItDoes: 'Predicts which files could break before you edit or commit any code.',
    whatYouUseItFor: 'Search any file path (like app/main.py) to see coupled files and test impact before merging.',
  },
  {
    number: '2',
    tab: 'risk-fingerprint',
    title: 'Risk Fingerprint',
    badge: 'Health Score',
    icon: Fingerprint,
    whatItDoes: 'Gives your project a calibrated 0–100 health score across 7 key code areas.',
    whatYouUseItFor: 'Quickly see if code is clean and stable or carrying high complexity, test gaps, or dependency risk.',
  },
  {
    number: '3',
    tab: 'risk-evolution',
    title: 'Risk Evolution & History',
    badge: 'Timeline',
    icon: TrendingUp,
    whatItDoes: 'Tracks how your repository risk went up or down over time across past commits.',
    whatYouUseItFor: 'See whether recent work made the project safer or more fragile and inspect correlated commits.',
  },
  {
    number: '4',
    tab: 'ownership-risk',
    title: 'Knowledge & Ownership Risk',
    badge: 'Team Insights',
    icon: Users,
    whatItDoes: 'Identifies contributor knowledge concentration across modules without exposing emails.',
    whatYouUseItFor: 'Spot bus-factor bottlenecks—modules maintained mostly by one contributor.',
  },
  {
    number: '5',
    tab: 'risk-graph',
    title: 'Risk Propagation Graph',
    badge: 'Dependency Map',
    icon: Network,
    whatItDoes: 'Maps how source files import and co-change with each other.',
    whatYouUseItFor: 'Explore the force-directed dependency graph to see how changes ripple downstream.',
  },
  {
    number: '6',
    tab: 'fix-priority',
    title: 'Fix Priority List',
    badge: 'To-Do Ranking',
    icon: ListOrdered,
    whatItDoes: 'Ranks files from highest to lowest priority for fixes and cleanups.',
    whatYouUseItFor: 'Filter, search, and sort an actionable to-do table of the most critical files to fix first.',
  },
  {
    number: '7',
    tab: 'contract-consistency',
    title: 'Contract Consistency Checker',
    badge: 'Docs & Sync',
    icon: FileCheck,
    whatItDoes: 'Checks that your code, documentation, OpenAPI specs, and CI configs agree.',
    whatYouUseItFor: 'Catch outdated README endpoints, missing env vars, or out-of-sync CI scripts early.',
  },
];

interface HomePageProps {
  activeRepo: RepositoryDetail | null;
  outcomeBanner: { outcome: string | null; message: string | null };
  onAnalyze: (url: string, force?: boolean) => void;
  isSubmitting: boolean;
}

export const HomePage: React.FC<HomePageProps> = ({
  activeRepo,
  outcomeBanner,
  onAnalyze,
  isSubmitting,
}) => {
  const navigate = useNavigate();
  const [repoInput, setRepoInput] = useState('');
  const [inputError, setInputError] = useState<string | null>(null);
  const [recentRepos, setRecentRepos] = useState<RepositorySummary[]>([]);
  const [isLoadingRecent, setIsLoadingRecent] = useState(true);
  const [recentError, setRecentError] = useState<string | null>(null);

  const loadRecent = async () => {
    setIsLoadingRecent(true);
    setRecentError(null);
    try {
      const list = await api.listRepositories();
      setRecentRepos(list);
    } catch (err: unknown) {
      setRecentError(err instanceof Error ? err.message : 'Unable to load recent analyses.');
    } finally {
      setIsLoadingRecent(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    api
      .listRepositories()
      .then((list) => {
        if (!cancelled) {
          setRecentRepos(list);
          setRecentError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setRecentError(err instanceof Error ? err.message : 'Unable to load recent analyses.');
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoadingRecent(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeRepo?.id, activeRepo?.status, activeRepo?.snapshot_count]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = repoInput.trim();
    if (!trimmed) {
      setInputError('Public github.com repositories only — enter a URL like https://github.com/tiangolo/typer.');
      return;
    }
    if (!GITHUB_URL_REGEX.test(trimmed)) {
      setInputError('Public github.com repositories only (https://github.com/owner/repo).');
      return;
    }
    setInputError(null);
    onAnalyze(trimmed, false);
  };

  const handleSample = (url: string) => {
    setRepoInput(url);
    setInputError(null);
    onAnalyze(url, false);
  };

  const bannerMessage = outcomeBanner.message || activeRepo?.outcome_message;
  const bannerOutcome = outcomeBanner.outcome || activeRepo?.analysis_outcome;
  const isActiveRunning = activeRepo && (activeRepo.status === 'pending' || activeRepo.status === 'analyzing');

  return (
    <motion.div
      className="page-stack"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Hero + Big URL Input */}
      <section className="card hero-card" aria-labelledby="home-hero-title">
        <div className="hero-inner">
          <div className="hero-tag">
            <Sparkles size={14} aria-hidden="true" />
            <span>INTELLIGENT GITHUB REPOSITORY ANALYZER</span>
          </div>

          <h1 id="home-hero-title" className="hero-title">
            Inspect Code Health, Track Risk Changes &amp; Compare Commits
          </h1>

          <p className="hero-lead">
            Submit any public <code>github.com</code> repository URL to audit structural complexity, git churn, test coverage, ownership distribution, and cross-artifact contracts. Re-submit anytime after pushing fixes to measure whether risk rose or fell.
          </p>

          <form onSubmit={handleSubmit} className="hero-form" noValidate>
            <label htmlFor="home-repo-url" className="sr-only">
              Public GitHub Repository URL
            </label>
            <input
              id="home-repo-url"
              type="url"
              placeholder="https://github.com/owner/repo (public github.com repositories only)"
              value={repoInput}
              onChange={(e) => {
                setRepoInput(e.target.value);
                if (inputError) setInputError(null);
              }}
              aria-invalid={Boolean(inputError)}
              aria-describedby={inputError ? 'home-url-error' : undefined}
              className={`input-control hero-input ${inputError ? 'has-error' : ''}`}
            />
            <button type="submit" disabled={isSubmitting} className="btn btn-primary btn-lg">
              {isSubmitting ? (
                <>
                  <Loader2 size={17} className="spin-icon" aria-hidden="true" />
                  <span>Starting...</span>
                </>
              ) : (
                <>
                  <span>Analyze Repository</span>
                  <ArrowRight size={17} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {inputError && (
            <div id="home-url-error" className="input-error-text" role="alert">
              <AlertTriangle size={15} aria-hidden="true" />
              <span>{inputError}</span>
            </div>
          )}

          {/* Two Curated Example Groups */}
          <div className="sample-groups-wrap">
            {SAMPLE_REPO_GROUPS.map((group) => (
              <div key={group.id} className="sample-group">
                <div className="sample-group-header">
                  <h2 className="sample-group-title">{group.title}</h2>
                  <span className="sample-group-sub">{group.subtitle}</span>
                </div>
                <div className="grid-auto-md">
                  {group.items.map((sample) => (
                    <article key={sample.url} className="card card-subtle card-interactive sample-card">
                      <div className="flex-between">
                        <code className="sample-repo-name">{sample.name}</code>
                        <RiskBadge
                          level={sample.lastMeasuredLevel}
                          label={`Last measured ~${sample.lastMeasuredScore}/100`}
                          title="Historical measurement hint; live score is computed when analysis completes"
                        />
                      </div>
                      <p className="sample-repo-desc">{sample.description}</p>
                      <button
                        type="button"
                        disabled={isSubmitting}
                        onClick={() => handleSample(sample.url)}
                        className="btn btn-secondary btn-sm"
                        style={{ alignSelf: 'flex-start', marginTop: 'auto' }}
                      >
                        <span>Analyze</span>
                        <ArrowRight size={14} aria-hidden="true" />
                      </button>
                    </article>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Inline Active Analysis Progress / Executive Summary on Landing Page */}
      {isActiveRunning && activeRepo && (
        <section className="page-stack" aria-live="polite">
          <div className="flex-between">
            <div>
              <div className="page-eyebrow">Live Analysis</div>
              <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 700, marginTop: '2px' }}>
                Analyzing {activeRepo.owner}/{activeRepo.name}
              </h2>
            </div>
            <button
              type="button"
              onClick={() => navigate(`/repo/${activeRepo.id}/overview`)}
              className="btn btn-secondary btn-sm"
            >
              <span>Open Detailed View</span>
              <ArrowRight size={14} aria-hidden="true" />
            </button>
          </div>
          <AnalysisStepper stage={activeRepo.progress_stage} percent={activeRepo.progress_percent} />
        </section>
      )}

      {activeRepo?.status === 'failed' && (
        <ErrorState
          title={`Analysis failed for ${activeRepo.owner}/${activeRepo.name}`}
          message={activeRepo.error_message || 'The repository could not be analyzed.'}
          onRetry={() => onAnalyze(activeRepo.url, true)}
        />
      )}

      {activeRepo?.status === 'completed' && (
        <section className="page-stack" aria-label="Latest analysis summary">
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
                    onClick={() => onAnalyze(activeRepo.url, true)}
                    className="btn btn-outline btn-sm"
                  >
                    Force re-analyze
                  </button>
                )}
                {activeRepo.snapshot_count >= 2 && (
                  <button
                    type="button"
                    onClick={() => navigate(`/repo/${activeRepo.id}/compare`)}
                    className="btn btn-primary btn-sm"
                  >
                    <GitCompareArrows size={14} aria-hidden="true" />
                    <span>Open Comparison</span>
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => navigate(`/repo/${activeRepo.id}/overview`)}
                  className="btn btn-secondary btn-sm"
                >
                  <span>Open Full Dashboard</span>
                  <ArrowRight size={14} aria-hidden="true" />
                </button>
              </div>
            </div>
          )}

          <div className="grid-auto-sm">
            <div className="card">
              <div className="flex-between" style={{ marginBottom: '6px' }}>
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
                  OVERALL RISK SCORE
                </span>
                <Shield size={14} color="var(--color-accent-sky)" aria-hidden="true" />
              </div>
              <div className="flex-row" style={{ justifyContent: 'space-between' }}>
                <span style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                  {activeRepo.overall_risk_score ?? 0}/100
                </span>
                <RiskBadge level={activeRepo.overall_risk_level ?? 'LOW'} />
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
                {activeRepo.owner}/{activeRepo.name}
                {activeRepo.latest_commit_sha ? ` (${activeRepo.latest_commit_sha.slice(0, 7)})` : ''}
              </div>
            </div>

            <div className="card">
              <div className="flex-between" style={{ marginBottom: '6px' }}>
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
                  CRITICAL FIXES NEEDED
                </span>
                <AlertTriangle size={14} color="var(--color-risk-high)" aria-hidden="true" />
              </div>
              <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                {activeRepo.critical_findings_count}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
                {activeRepo.high_priority_modules_count} high/critical priority modules
              </div>
            </div>

            <div className="card">
              <div className="flex-between" style={{ marginBottom: '6px' }}>
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
                  DOC &amp; CODE MISMATCHES
                </span>
                <FileCheck size={14} color="var(--color-accent-sky)" aria-hidden="true" />
              </div>
              <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                {activeRepo.contract_inconsistencies_count}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
                Verified across code, docs &amp; config
              </div>
            </div>

            <div className="card">
              <div className="flex-between" style={{ marginBottom: '6px' }}>
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
                  TEST COVERAGE RATIO
                </span>
                <CheckCircle2 size={14} color="var(--color-risk-low)" aria-hidden="true" />
              </div>
              <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                {activeRepo.stats?.test_protection_ratio ?? 0}%
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
                {activeRepo.stats?.total_files ?? 0} files ({activeRepo.stats?.total_commits ?? 0} commits)
              </div>
            </div>
          </div>
        </section>
      )}

      {/* The 7 Core Features Explained (immediately below Hero, matching previous landing page) */}
      <section className="page-stack" aria-labelledby="core-features-heading">
        <div>
          <div className="page-eyebrow flex-row">
            <Info size={14} aria-hidden="true" />
            <span>The 7 Core Features Explained</span>
          </div>
          <h2 id="core-features-heading" style={{ fontSize: 'var(--text-xl)', fontWeight: 700, marginTop: '4px' }}>
            What This Tool Does &amp; What You Can Inspect
          </h2>
        </div>
        <div className="grid-auto-lg">
          {CORE_FEATURES_GUIDE.map((item) => {
            const Icon = item.icon;
            const canJump = activeRepo?.status === 'completed';
            return (
              <article
                key={item.number}
                className={`card card-subtle flex-col-sm ${canJump ? 'card-interactive' : ''}`}
              >
                <div className="flex-between">
                  <div className="flex-row">
                    <span className="navbar-logo-icon" aria-hidden="true">
                      <Icon size={15} />
                    </span>
                    <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
                      {item.number}. {item.title}
                    </h3>
                  </div>
                  <span className="risk-badge INFO">{item.badge}</span>
                </div>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                  <strong style={{ color: 'var(--color-text-primary)' }}>What it does: </strong>
                  {item.whatItDoes}
                </p>
                <div className="card" style={{ padding: '10px 12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', borderLeft: '3px solid var(--color-accent-strong)' }}>
                  <strong style={{ color: 'var(--color-text-primary)' }}>What you use it for: </strong>
                  {item.whatYouUseItFor}
                </div>
                {canJump && activeRepo && (
                  <button
                    type="button"
                    onClick={() => navigate(`/repo/${activeRepo.id}/${item.tab}`)}
                    className="btn btn-secondary btn-xs"
                    style={{ alignSelf: 'flex-start', marginTop: 'auto' }}
                  >
                    <span>Inspect {activeRepo.name}</span>
                    <ArrowRight size={12} aria-hidden="true" />
                  </button>
                )}
              </article>
            );
          })}
        </div>
      </section>

      {/* Recent Analyses List with Score Sparklines */}
      <section className="card" aria-labelledby="recent-analyses-heading">
        <div className="flex-between" style={{ marginBottom: 'var(--space-4)' }}>
          <div className="flex-row">
            <Clock size={17} color="var(--color-accent-sky)" aria-hidden="true" />
            <h2 id="recent-analyses-heading" style={{ fontSize: 'var(--text-xl)', fontWeight: 700 }}>
              Recent Analyses
            </h2>
          </div>
          <button
            type="button"
            onClick={() => void loadRecent()}
            className="btn btn-secondary btn-xs"
            aria-label="Refresh recent analyses list"
          >
            <RefreshCw size={12} aria-hidden="true" />
            <span>Refresh</span>
          </button>
        </div>

        {isLoadingRecent ? (
          <PageSkeleton cards={2} />
        ) : recentError ? (
          <div className="flex-between card card-subtle card-danger-left">
            <span style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-md)' }}>
              {recentError}
            </span>
            <button type="button" onClick={() => void loadRecent()} className="btn btn-secondary btn-sm">
              Retry
            </button>
          </div>
        ) : recentRepos.length === 0 ? (
          <div className="card card-subtle" style={{ textAlign: 'center', padding: 'var(--space-6)', color: 'var(--color-text-muted)' }}>
            No repositories analyzed yet. Submit a GitHub URL or choose an example above to begin.
          </div>
        ) : (
          <div className="flex-col-sm">
            {recentRepos.map((item) => {
              const latestScore =
                item.recent_scores.length > 0
                  ? item.recent_scores[item.recent_scores.length - 1]
                  : null;
              const badgeLevel =
                item.status === 'failed'
                  ? 'CRITICAL'
                  : item.status !== 'completed'
                    ? 'INFO'
                    : latestScore !== null
                      ? latestScore >= 75
                        ? 'CRITICAL'
                        : latestScore >= 50
                          ? 'HIGH'
                          : latestScore >= 25
                            ? 'MEDIUM'
                            : 'LOW'
                      : 'LOW';

              return (
                <div key={item.id} className="recent-repo-row">
                  <div style={{ minWidth: '200px', flex: 1 }}>
                    <div className="flex-row">
                      <code style={{ fontWeight: 600, fontSize: 'var(--text-base)' }}>
                        {item.owner}/{item.name}
                      </code>
                      {item.latest_commit_sha && (
                        <code className="inline-code-pill">{item.latest_commit_sha.slice(0, 7)}</code>
                      )}
                      <RiskBadge
                        level={badgeLevel}
                        label={
                          item.status === 'completed' && latestScore !== null
                            ? `${latestScore}/100`
                            : item.status.toUpperCase()
                        }
                      />
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '4px' }}>
                      {item.snapshot_count} snapshot{item.snapshot_count === 1 ? '' : 's'}
                      {item.analyzed_at ? ` • Updated ${new Date(item.analyzed_at).toLocaleString()}` : ''}
                    </div>
                  </div>

                  {item.recent_scores.length > 0 && <Sparkline scores={item.recent_scores} />}

                  <div className="flex-row">
                    {item.snapshot_count >= 2 && (
                      <button
                        type="button"
                        onClick={() => navigate(`/repo/${item.id}/compare`)}
                        className="btn btn-outline btn-sm"
                      >
                        <GitCompareArrows size={14} aria-hidden="true" />
                        <span>Compare</span>
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => navigate(`/repo/${item.id}/overview`)}
                      className="btn btn-secondary btn-sm"
                    >
                      <span>Open Dashboard</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </motion.div>
  );
};
