import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts';
import {
  ArrowDownRight,
  ArrowUpRight,
  GitCommitHorizontal,
  Info,
  Minus,
  RefreshCw
} from 'lucide-react';
import { api } from '../services/api';
import { ComparisonResponse, SnapshotSummary } from '../types';
import { CircularGauge } from '../components/CircularGauge';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';

type CompareSubTab = 'dimensions' | 'files' | 'fix-priorities' | 'contracts' | 'git';

interface ComparePageProps {
  repoUrl?: string;
  onForceReanalyze?: (url: string, force?: boolean) => void;
}

export const ComparePage: React.FC<ComparePageProps> = ({ repoUrl, onForceReanalyze }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const repoId = Number(id);

  const [snapshots, setSnapshots] = useState<SnapshotSummary[]>([]);
  const [fromId, setFromId] = useState<number | undefined>(undefined);
  const [toId, setToId] = useState<number | undefined>(undefined);
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [activeSubTab, setActiveSubTab] = useState<CompareSubTab>('dimensions');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const applyComparisonPayload = useCallback(
    (hist: { snapshots: SnapshotSummary[] }, comp: ComparisonResponse, selectedFrom?: number, selectedTo?: number) => {
      setSnapshots(hist.snapshots);
      setComparison(comp);
      setError(null);
      if (comp.from_snapshot && selectedFrom === undefined) setFromId(comp.from_snapshot.id);
      if (comp.to_snapshot && selectedTo === undefined) setToId(comp.to_snapshot.id);
    },
    []
  );

  const loadComparison = useCallback(async (selectedFrom?: number, selectedTo?: number) => {
    if (!Number.isInteger(repoId) || repoId <= 0) return;
    setIsLoading(true);
    setError(null);
    try {
      const [hist, comp] = await Promise.all([
        api.getRepositoryHistory(repoId),
        api.compareSnapshots(repoId, selectedFrom, selectedTo),
      ]);
      applyComparisonPayload(hist, comp, selectedFrom, selectedTo);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to load snapshot comparison.');
    } finally {
      setIsLoading(false);
    }
  }, [applyComparisonPayload, repoId]);

  useEffect(() => {
    if (!Number.isInteger(repoId) || repoId <= 0) return;
    let cancelled = false;
    Promise.all([api.getRepositoryHistory(repoId), api.compareSnapshots(repoId)])
      .then(([hist, comp]) => {
        if (!cancelled) applyComparisonPayload(hist, comp);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Unable to load snapshot comparison.');
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [applyComparisonPayload, repoId]);

  const handleSelectSnapshotPair = (nextFrom?: number, nextTo?: number) => {
    setFromId(nextFrom);
    setToId(nextTo);
    void loadComparison(nextFrom, nextTo);
  };

  if (isLoading && !comparison) return <PageSkeleton cards={4} />;
  if (error) return <ErrorState message={error} onRetry={() => void loadComparison(fromId, toId)} />;

  if (!comparison || !comparison.has_comparison) {
    return (
      <div className="page-stack">
        <div>
          <div className="page-eyebrow">Snapshot Comparison</div>
          <h1 className="page-title">Compare Analyses</h1>
          <p className="page-subtitle">
            Compare any two completed snapshots to see whether repository risk increased or decreased.
          </p>
        </div>
        <EmptyState
          title={comparison?.verdict || 'Not enough snapshots yet'}
          description={
            comparison?.summary ||
            'Baseline saved. Analyse again after your changes to see the difference.'
          }
          actionLabel={repoUrl && onForceReanalyze ? 'Force re-analyze now' : 'Back to Dashboard'}
          onAction={() => {
            if (repoUrl && onForceReanalyze) {
              onForceReanalyze(repoUrl, true);
              navigate(`/repo/${repoId}/overview`);
            } else {
              navigate(`/repo/${repoId}/overview`);
            }
          }}
        />
      </div>
    );
  }

  const verdictClass =
    comparison.verdict === 'Risk increased'
      ? 'is-increased'
      : comparison.verdict === 'Risk decreased'
        ? 'is-decreased'
        : 'is-unchanged';

  const chartData = comparison.dimensions.map((d) => ({
    name: d.name.replace(' Risk', ''),
    delta: d.delta,
    contribution: d.weighted_contribution,
  }));

  return (
    <motion.div
      className="page-stack"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      <div className="flex-between">
        <div>
          <div className="page-eyebrow">Snapshot Comparison</div>
          <h1 className="page-title">Before vs. After Risk Comparison</h1>
          <p className="page-subtitle">
            Compare concrete dimension, file, fix-priority, contract, and git commit changes between two snapshots.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadComparison(fromId, toId)}
          className="btn btn-secondary btn-sm"
        >
          <RefreshCw size={14} aria-hidden="true" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Snapshot History Selector */}
      {snapshots.length >= 2 && (
        <section className="card" aria-label="Snapshot timeline selector">
          <div className="flex-between" style={{ marginBottom: 'var(--space-3)' }}>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
              Snapshot History ({snapshots.length} saved)
            </h2>
            <div className="flex-row">
              <label htmlFor="from-snap-select" style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                From:
              </label>
              <select
                id="from-snap-select"
                className="select-control"
                value={fromId ?? ''}
                onChange={(e) => handleSelectSnapshotPair(Number(e.target.value), toId)}
              >
                {snapshots.map((s) => (
                  <option key={s.id} value={s.id}>
                    #{s.id} • {s.short_sha} ({s.overall_score}/100) — {new Date(s.created_at).toLocaleDateString()}
                  </option>
                ))}
              </select>

              <label htmlFor="to-snap-select" style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                To:
              </label>
              <select
                id="to-snap-select"
                className="select-control"
                value={toId ?? ''}
                onChange={(e) => handleSelectSnapshotPair(fromId, Number(e.target.value))}
              >
                {snapshots.map((s) => (
                  <option key={s.id} value={s.id}>
                    #{s.id} • {s.short_sha} ({s.overall_score}/100) — {new Date(s.created_at).toLocaleDateString()}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex-row">
            {snapshots.map((s) => {
              const isFrom = s.id === fromId;
              const isTo = s.id === toId;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => handleSelectSnapshotPair(fromId === s.id ? fromId : toId ?? s.id, s.id)}
                  className={`btn btn-xs ${isTo ? 'btn-primary' : isFrom ? 'btn-outline' : 'btn-secondary'}`}
                  title={`Snapshot #${s.id} at ${s.commit_sha}`}
                >
                  <code>{s.short_sha}</code>
                  <span>{s.overall_score}</span>
                  {isFrom && <span>(From)</span>}
                  {isTo && <span>(To)</span>}
                </button>
              );
            })}
          </div>
        </section>
      )}

      {/* Verdict Banner */}
      <section className={`verdict-banner ${verdictClass}`} aria-live="polite">
        <div className="flex-row" style={{ gap: 'var(--space-4)', flex: 1 }}>
          <motion.div
            className="verdict-icon-circle"
            initial={{ scale: 0.75, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: 'spring', stiffness: 260, damping: 18 }}
          >
            {comparison.verdict === 'Risk increased' ? (
              <ArrowUpRight size={28} aria-hidden="true" />
            ) : comparison.verdict === 'Risk decreased' ? (
              <ArrowDownRight size={28} aria-hidden="true" />
            ) : (
              <Minus size={28} aria-hidden="true" />
            )}
          </motion.div>
          <div style={{ flex: 1, minWidth: '220px' }}>
            <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.6px' }}>
              Comparison Verdict (Threshold &plusmn;{comparison.verdict_threshold} pts)
            </div>
            <h2 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
              {comparison.verdict} ({comparison.overall_delta >= 0 ? `+${comparison.overall_delta}` : comparison.overall_delta} pts)
            </h2>
            <p style={{ fontSize: 'var(--text-base)', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
              {comparison.summary}
            </p>
          </div>
        </div>
      </section>

      {/* Before / After Gauges + Two-Verdict Split */}
      <div className="grid-auto-lg">
        <div className="card flex-between" style={{ justifyContent: 'space-around' }}>
          <CircularGauge
            score={comparison.overall_before ?? 0}
            label={`Before (${comparison.from_snapshot?.short_sha ?? ''})`}
            size={138}
          />
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', fontWeight: 600 }}>OVERALL DELTA</div>
            <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
              {comparison.overall_delta >= 0 ? `+${comparison.overall_delta}` : comparison.overall_delta}
            </div>
          </div>
          <CircularGauge
            score={comparison.overall_after ?? 0}
            label={`After (${comparison.to_snapshot?.short_sha ?? ''})`}
            size={138}
          />
        </div>

        <div className="card flex-col-md">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>Signal Breakdown</h2>
          {comparison.code_state_verdict && (
            <div className="card card-subtle">
              <div className="flex-between">
                <strong>{comparison.code_state_verdict.label}</strong>
                <RiskBadge
                  level={
                    comparison.code_state_verdict.verdict === 'Risk increased'
                      ? 'HIGH'
                      : comparison.code_state_verdict.verdict === 'Risk decreased'
                        ? 'LOW'
                        : 'NEUTRAL'
                  }
                  label={`${comparison.code_state_verdict.verdict} (${comparison.code_state_verdict.weighted_delta >= 0 ? `+${comparison.code_state_verdict.weighted_delta}` : comparison.code_state_verdict.weighted_delta})`}
                />
              </div>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                {comparison.code_state_verdict.note}
              </p>
            </div>
          )}

          {comparison.history_people_verdict && (
            <div className="card card-subtle">
              <div className="flex-between">
                <strong>{comparison.history_people_verdict.label}</strong>
                <RiskBadge
                  level={
                    comparison.history_people_verdict.verdict === 'Risk increased'
                      ? 'MEDIUM'
                      : comparison.history_people_verdict.verdict === 'Risk decreased'
                        ? 'LOW'
                        : 'NEUTRAL'
                  }
                  label={`${comparison.history_people_verdict.verdict} (${comparison.history_people_verdict.weighted_delta >= 0 ? `+${comparison.history_people_verdict.weighted_delta}` : comparison.history_people_verdict.weighted_delta})`}
                />
              </div>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                <Info size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} aria-hidden="true" />
                {comparison.history_people_verdict.note}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Diverging Bar Chart of Dimension Deltas */}
      <section className="card" aria-label="Dimension changes chart">
        <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: 'var(--space-3)' }}>
          Dimension Score Changes (After minus Before)
        </h2>
        <div style={{ width: '100%', height: '270px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical" margin={{ top: 8, right: 24, left: 40, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis type="number" tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
              <YAxis type="category" dataKey="name" width={130} tick={{ fill: 'var(--color-text-primary)', fontSize: 12 }} />
              <ReferenceLine x={0} stroke="var(--color-border-strong)" />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'var(--color-bg-card-solid)',
                  border: '1px solid var(--color-border-strong)',
                  borderRadius: '8px',
                  color: 'var(--color-text-primary)',
                }}
              />
              <Bar dataKey="delta" name="Score Delta" radius={[4, 4, 4, 4]}>
                {chartData.map((entry, idx) => (
                  <Cell
                    key={idx}
                    fill={entry.delta > 0 ? '#f43f5e' : entry.delta < 0 ? '#10b981' : '#64748b'}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Evidence Tabs */}
      <section className="card flex-col-md" aria-label="Detailed comparison evidence">
        <div className="subtabs-bar" role="tablist" aria-label="Comparison evidence sections">
          {(
            [
              ['dimensions', 'Dimensions'],
              ['files', 'Files'],
              ['fix-priorities', 'Fix priorities'],
              ['contracts', 'Contract findings'],
              ['git', 'Git changes'],
            ] as Array<[CompareSubTab, string]>
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={activeSubTab === key}
              onClick={() => setActiveSubTab(key)}
              className={`btn btn-sm ${activeSubTab === key ? 'btn-primary' : 'btn-secondary'}`}
            >
              {label}
            </button>
          ))}
        </div>

        {activeSubTab === 'dimensions' && (
          <div className="table-responsive">
            <table className="responsive-stack">
              <thead>
                <tr>
                  <th>Dimension</th>
                  <th>Group</th>
                  <th>Before</th>
                  <th>After</th>
                  <th>Delta</th>
                  <th>Weight</th>
                  <th>Weighted Contribution</th>
                </tr>
              </thead>
              <tbody>
                {comparison.dimensions.map((d) => (
                  <tr key={d.key}>
                    <td data-label="Dimension" style={{ fontWeight: 600 }}>{d.name}</td>
                    <td data-label="Group">
                      <RiskBadge
                        level="NEUTRAL"
                        label={d.signal_group === 'code_state' ? 'Code-state' : 'History & people'}
                      />
                    </td>
                    <td data-label="Before">{d.before}</td>
                    <td data-label="After">{d.after}</td>
                    <td data-label="Delta" style={{ fontWeight: 700, color: d.delta > 0 ? 'var(--color-risk-high)' : d.delta < 0 ? 'var(--color-risk-low)' : 'var(--color-text-muted)' }}>
                      {d.delta > 0 ? `+${d.delta}` : d.delta}
                    </td>
                    <td data-label="Weight">{d.weight}</td>
                    <td data-label="Contribution" style={{ fontWeight: 600 }}>
                      {d.weighted_contribution > 0 ? `+${d.weighted_contribution}` : d.weighted_contribution}
                    </td>
                  </tr>
                ))}
                <tr>
                  <td colSpan={4} style={{ fontWeight: 700 }}>Total</td>
                  <td style={{ fontWeight: 700 }}>
                    {comparison.overall_delta > 0 ? `+${comparison.overall_delta}` : comparison.overall_delta}
                  </td>
                  <td>1.00</td>
                  <td style={{ fontWeight: 700 }}>
                    {comparison.contributions_sum > 0 ? `+${comparison.contributions_sum}` : comparison.contributions_sum}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        )}

        {activeSubTab === 'files' && (
          <div className="grid-auto-lg">
            <div>
              <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: 'var(--space-3)', color: 'var(--color-risk-high)' }}>
                Top Files Whose Risk Rose ({comparison.top_files_risen.length})
              </h3>
              {comparison.top_files_risen.length === 0 ? (
                <p style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>No files increased in risk.</p>
              ) : (
                <div className="flex-col-sm">
                  {comparison.top_files_risen.map((f) => (
                    <div key={f.path} className="card card-subtle">
                      <div className="flex-between">
                        <code style={{ fontWeight: 600, wordBreak: 'break-all' }}>{f.path}</code>
                        <RiskBadge level="HIGH" label={`+${f.risk_delta} (${f.risk_before} → ${f.risk_after})`} />
                      </div>
                      <div className="flex-row" style={{ marginTop: '8px' }}>
                        {f.signal_changes.map((sig, i) => (
                          <span key={i} className="inline-code-pill">{sig}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div>
              <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: 'var(--space-3)', color: 'var(--color-risk-low)' }}>
                Top Files Whose Risk Fell ({comparison.top_files_fell.length})
              </h3>
              {comparison.top_files_fell.length === 0 ? (
                <p style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>No files decreased in risk.</p>
              ) : (
                <div className="flex-col-sm">
                  {comparison.top_files_fell.map((f) => (
                    <div key={f.path} className="card card-subtle">
                      <div className="flex-between">
                        <code style={{ fontWeight: 600, wordBreak: 'break-all' }}>{f.path}</code>
                        <RiskBadge level="LOW" label={`${f.risk_delta} (${f.risk_before} → ${f.risk_after})`} />
                      </div>
                      <div className="flex-row" style={{ marginTop: '8px' }}>
                        {f.signal_changes.map((sig, i) => (
                          <span key={i} className="inline-code-pill">{sig}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {activeSubTab === 'fix-priorities' && comparison.fix_priority_changes && (
          <div className="grid-auto-md">
            <div className="card card-subtle card-success-left">
              <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: '8px' }}>
                Resolved / Improved ({comparison.fix_priority_changes.resolved.length})
              </h3>
              {comparison.fix_priority_changes.resolved.map((it) => (
                <div key={it.target_path} style={{ fontSize: 'var(--text-sm)', marginBottom: '6px' }}>
                  <code>{it.target_path}</code> ({it.risk_before} &rarr; {it.risk_after ?? 'Cleared'})
                </div>
              ))}
              {comparison.fix_priority_changes.resolved.length === 0 && (
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>None</span>
              )}
            </div>

            <div className="card card-subtle card-danger-left">
              <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: '8px' }}>
                Newly Flagged ({comparison.fix_priority_changes.new.length})
              </h3>
              {comparison.fix_priority_changes.new.map((it) => (
                <div key={it.target_path} style={{ fontSize: 'var(--text-sm)', marginBottom: '6px' }}>
                  <code>{it.target_path}</code> ({it.priority_after} {it.risk_after})
                </div>
              ))}
              {comparison.fix_priority_changes.new.length === 0 && (
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>None</span>
              )}
            </div>

            <div className="card card-subtle card-warning-left">
              <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: '8px' }}>
                Still Open ({comparison.fix_priority_changes.still_open.length})
              </h3>
              {comparison.fix_priority_changes.still_open.slice(0, 10).map((it) => (
                <div key={it.target_path} style={{ fontSize: 'var(--text-sm)', marginBottom: '6px' }}>
                  <code>{it.target_path}</code> ({it.risk_before} &rarr; {it.risk_after})
                </div>
              ))}
              {comparison.fix_priority_changes.still_open.length === 0 && (
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>None</span>
              )}
            </div>
          </div>
        )}

        {activeSubTab === 'contracts' && comparison.contract_changes && (
          <div className="grid-auto-md">
            <div className="card card-subtle card-success-left">
              <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: '8px' }}>
                Resolved Contracts ({comparison.contract_changes.resolved.length})
              </h3>
              {comparison.contract_changes.resolved.map((c, idx) => (
                <div key={idx} style={{ fontSize: 'var(--text-sm)', marginBottom: '8px' }}>
                  <strong>{c.finding_type}</strong>: {c.message}
                </div>
              ))}
              {comparison.contract_changes.resolved.length === 0 && (
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>None resolved.</span>
              )}
            </div>

            <div className="card card-subtle card-danger-left">
              <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: '8px' }}>
                Newly Introduced ({comparison.contract_changes.newly_introduced.length})
              </h3>
              {comparison.contract_changes.newly_introduced.map((c, idx) => (
                <div key={idx} style={{ fontSize: 'var(--text-sm)', marginBottom: '8px' }}>
                  <strong>{c.finding_type}</strong> ({c.severity}): {c.message}
                </div>
              ))}
              {comparison.contract_changes.newly_introduced.length === 0 && (
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>None introduced.</span>
              )}
            </div>
          </div>
        )}

        {activeSubTab === 'git' && comparison.git_changes && (
          <div className="flex-col-md">
            {comparison.git_changes.note && (
              <div className="card card-subtle card-warning-left" style={{ fontSize: 'var(--text-md)' }}>
                {comparison.git_changes.note}
              </div>
            )}

            <div className="grid-auto-sm">
              <div className="card card-subtle">
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>COMMITS IN RANGE</span>
                <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                  {comparison.git_changes.commit_count}
                </div>
              </div>
              <div className="card card-subtle">
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>AUTHORS (NAMES ONLY)</span>
                <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                  {comparison.git_changes.authors_count}
                </div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)' }}>
                  {comparison.git_changes.author_names.join(', ')}
                </div>
              </div>
              <div className="card card-subtle">
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>FILES CHANGED</span>
                <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>
                  {comparison.git_changes.files_changed_count}
                </div>
              </div>
            </div>

            {comparison.git_changes.commits.length > 0 && (
              <div className="flex-col-sm">
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 600 }}>
                  Recent Commits Between Snapshots (up to 10)
                </h3>
                {comparison.git_changes.commits.map((c) => (
                  <div key={c.short_sha} className="recent-repo-row">
                    <div className="flex-row">
                      <GitCommitHorizontal size={14} color="var(--color-accent-sky)" aria-hidden="true" />
                      <code className="inline-code-pill">{c.short_sha}</code>
                      <span style={{ fontSize: 'var(--text-md)' }}>{c.subject}</span>
                    </div>
                    <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                      {c.author_name}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>
    </motion.div>
  );
};

export default ComparePage;
