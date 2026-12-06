import React, { Suspense, lazy, useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { Navbar } from './components/Navbar';
import { NavigationTabs } from './components/NavigationTabs';
import { Footer } from './components/Footer';
import { EvidenceDrawer } from './components/EvidenceDrawer';
import { ToastContainer, ToastMessage } from './components/Toast';
import { PageSkeleton } from './components/PageStates';
import { api } from './services/api';
import {
  RepositoryDetail,
  RiskFingerprint,
  ChangeImpactPrediction,
  RiskTimelineResponse,
  OwnershipResponse,
  PropagationGraphResponse,
  FixPriorityItem,
  ContractConsistencyResponse,
  EvaluationResponse,
  EvidenceData
} from './types';

const HomePage = lazy(() => import('./pages/HomePage').then((m) => ({ default: m.HomePage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const ComparePage = lazy(() => import('./pages/ComparePage'));
const ChangeImpactPage = lazy(() => import('./pages/ChangeImpactPage'));
const RiskFingerprintPage = lazy(() => import('./pages/RiskFingerprintPage'));
const RiskEvolutionPage = lazy(() => import('./pages/RiskEvolutionPage'));
const OwnershipRiskPage = lazy(() => import('./pages/OwnershipRiskPage'));
const PropagationGraphPage = lazy(() => import('./pages/PropagationGraphPage'));
const FixPriorityPage = lazy(() => import('./pages/FixPriorityPage'));
const ContractConsistencyPage = lazy(() => import('./pages/ContractConsistencyPage'));
const EvaluationPage = lazy(() => import('./pages/EvaluationPage'));
const PrivacyPolicy = lazy(() => import('./pages/PrivacyPolicy'));
const TermsPage = lazy(() => import('./pages/TermsPage'));
const NotFound = lazy(() => import('./pages/NotFound'));

function getErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}

const ROUTE_TITLES: Record<string, string> = {
  overview: 'Dashboard | Repository Intelligence',
  compare: 'Compare Snapshots | Repository Intelligence',
  'change-impact': 'Change Impact Prediction | Repository Intelligence',
  'risk-fingerprint': 'Risk Fingerprint | Repository Intelligence',
  'risk-evolution': 'Risk Evolution & Root Causes | Repository Intelligence',
  'ownership-risk': 'Knowledge Concentration & Ownership | Repository Intelligence',
  'risk-graph': 'Risk Propagation Graph | Repository Intelligence',
  'fix-priority': 'Multi-Signal Fix Priority | Repository Intelligence',
  'contract-consistency': 'Contract Consistency Engine | Repository Intelligence',
  evaluation: 'Model Evaluation & Ablation | Repository Intelligence',
  privacy: 'Privacy Policy | Repository Intelligence',
  terms: 'Terms & Conditions | Repository Intelligence',
};

const ROUTE_DESCRIPTIONS: Record<string, string> = {
  overview: 'Inspect code health, test coverage, and risks in any public GitHub repository.',
  compare: 'Compare two analysis snapshots to see whether repository risk increased or decreased.',
  'change-impact': 'Predict which files could break before you make changes.',
  'risk-fingerprint': 'Evaluate overall repository safety across 7 key code health areas.',
  'risk-evolution': 'Track how code risk changed across past commits.',
  'ownership-risk': 'Inspect module knowledge concentration without exposing personal emails.',
  'risk-graph': 'Visualize how files connect and where bugs can spread.',
  'fix-priority': 'Filter and sort an ordered to-do list of high-risk files to fix first.',
  'contract-consistency': 'Check that code, docs, and configs match.',
  evaluation: 'Review accuracy scores and benchmarks for the prediction models.',
  privacy: 'Privacy policy, contributor anonymization, and data retention guarantees.',
  terms: 'Terms of service and analytical advisory scope.',
};

interface RepoWorkspaceProps {
  activeRepo: RepositoryDetail | null;
  isSubmitting: boolean;
  onAnalyze: (url: string, force?: boolean) => void;
  onNewRepo: () => void;
  onPredictFile: (targetFile: string) => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
  fingerprint: RiskFingerprint | null;
  predictions: ChangeImpactPrediction[];
  availableFiles: string[];
  timelineData: RiskTimelineResponse | null;
  ownershipData: OwnershipResponse | null;
  graphData: PropagationGraphResponse | null;
  fixPriorities: FixPriorityItem[];
  contractData: ContractConsistencyResponse | null;
  evalData: EvaluationResponse | null;
  isRepoLoading: boolean;
  isFeaturesLoading: boolean;
  repoError: string | null;
  featuresError: string | null;
  outcomeBanner: { outcome: string | null; message: string | null };
  loadRepoAndFeatures: (repoId: number) => Promise<void>;
}

const RepoWorkspace: React.FC<RepoWorkspaceProps> = ({
  activeRepo,
  isSubmitting,
  onAnalyze,
  onNewRepo,
  onPredictFile,
  onViewEvidence,
  fingerprint,
  predictions,
  availableFiles,
  timelineData,
  ownershipData,
  graphData,
  fixPriorities,
  contractData,
  evalData,
  isRepoLoading,
  isFeaturesLoading,
  repoError,
  featuresError,
  outcomeBanner,
  loadRepoAndFeatures,
}) => {
  const { id, tab } = useParams<{ id: string; tab?: string }>();
  const parsedId = Number(id);

  useEffect(() => {
    if (Number.isInteger(parsedId) && parsedId > 0) {
      if (!activeRepo || activeRepo.id !== parsedId) {
        void loadRepoAndFeatures(parsedId);
      }
    }
  }, [parsedId, activeRepo, loadRepoAndFeatures]);

  if (!Number.isInteger(parsedId) || parsedId <= 0) {
    return <NotFound />;
  }

  const activeTab = tab || 'overview';
  const retry = () => {
    void loadRepoAndFeatures(parsedId);
  };
  const effectiveError = repoError || featuresError;

  switch (activeTab) {
    case 'overview':
      return (
        <DashboardPage
          repo={activeRepo}
          fingerprint={fingerprint}
          fixPriorities={fixPriorities}
          isRepoLoading={isRepoLoading}
          isSubmitting={isSubmitting}
          repoError={repoError}
          outcomeBanner={outcomeBanner}
          onAnalyzeAgain={onAnalyze}
          onNewRepo={onNewRepo}
          onRetry={retry}
        />
      );
    case 'compare':
      return <ComparePage repoUrl={activeRepo?.url} onForceReanalyze={onAnalyze} />;
    case 'change-impact':
      return (
        <ChangeImpactPage
          predictions={predictions}
          availableFiles={availableFiles}
          onPredict={onPredictFile}
          isLoading={isSubmitting}
          isPageLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'risk-fingerprint':
      return (
        <RiskFingerprintPage
          fingerprint={fingerprint}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'risk-evolution':
      return (
        <RiskEvolutionPage
          timelineData={timelineData}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'ownership-risk':
      return (
        <OwnershipRiskPage
          ownershipData={ownershipData}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'risk-graph':
      return (
        <PropagationGraphPage
          graphData={graphData}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'fix-priority':
      return (
        <FixPriorityPage
          items={fixPriorities}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'contract-consistency':
      return (
        <ContractConsistencyPage
          contractData={contractData}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
          onViewEvidence={onViewEvidence}
        />
      );
    case 'evaluation':
      return (
        <EvaluationPage
          evalData={evalData}
          isLoading={isRepoLoading || isFeaturesLoading}
          error={effectiveError}
          onRetry={retry}
        />
      );
    default:
      return <NotFound />;
  }
};

export const App: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    const saved = window.localStorage.getItem('repo_intel_theme');
    return saved === 'light' ? 'light' : 'dark';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    window.localStorage.setItem('repo_intel_theme', theme);
  }, [theme]);

  const [activeRepo, setActiveRepo] = useState<RepositoryDetail | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);
  const [isRepoLoading, setIsRepoLoading] = useState<boolean>(false);
  const [isFeaturesLoading, setIsFeaturesLoading] = useState<boolean>(false);
  const [repoError, setRepoError] = useState<string | null>(null);
  const [featuresError, setFeaturesError] = useState<string | null>(null);
  const [outcomeBanner, setOutcomeBanner] = useState<{ outcome: string | null; message: string | null }>({
    outcome: null,
    message: null,
  });
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const [fingerprint, setFingerprint] = useState<RiskFingerprint | null>(null);
  const [predictions, setPredictions] = useState<ChangeImpactPrediction[]>([]);
  const [timelineData, setTimelineData] = useState<RiskTimelineResponse | null>(null);
  const [ownershipData, setOwnershipData] = useState<OwnershipResponse | null>(null);
  const [graphData, setGraphData] = useState<PropagationGraphResponse | null>(null);
  const [fixPriorities, setFixPriorities] = useState<FixPriorityItem[]>([]);
  const [contractData, setContractData] = useState<ContractConsistencyResponse | null>(null);
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);

  const [drawerState, setDrawerState] = useState<{
    isOpen: boolean;
    title: string;
    category: string;
    evidence: EvidenceData;
  }>({ isOpen: false, title: '', category: '', evidence: null });

  const pollTimerRef = useRef<number | null>(null);

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => clearPollTimer();
  }, [clearPollTimer]);

  const addToast = useCallback((type: 'success' | 'error' | 'info', text: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const pathParts = location.pathname.split('/').filter(Boolean);
  const routeRepoId = pathParts[0] === 'repo' && pathParts[1] ? Number(pathParts[1]) : undefined;
  const currentTab =
    pathParts[0] === 'repo'
      ? pathParts[2] || 'overview'
      : pathParts[0] === 'privacy'
        ? 'privacy'
        : pathParts[0] === 'terms'
          ? 'terms'
          : pathParts.length === 0
            ? 'overview'
            : 'not-found';

  useEffect(() => {
    document.title =
      location.pathname === '/'
        ? 'Intelligent GitHub Repository Analyzer'
        : ROUTE_TITLES[currentTab] || '404 - Page Not Found | Repository Intelligence';
    const desc =
      ROUTE_DESCRIPTIONS[currentTab] || 'Smart GitHub repository code and risk analyzer.';
    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) {
      metaDesc.setAttribute('content', desc);
    }
  }, [currentTab, location.pathname]);

  const clearFeatureState = useCallback(() => {
    setFingerprint(null);
    setPredictions([]);
    setTimelineData(null);
    setOwnershipData(null);
    setGraphData(null);
    setFixPriorities([]);
    setContractData(null);
    setEvalData(null);
  }, []);

  const loadFeatures = useCallback(async (repoId: number) => {
    setIsFeaturesLoading(true);
    setFeaturesError(null);
    try {
      const [fpRes, predRes, timeRes, ownRes, graphRes, fixRes, conRes, evalRes] = await Promise.all([
        api.getRiskFingerprint(repoId).catch(() => null),
        api.getChangeImpactPredictions(repoId).catch(() => []),
        api.getRiskTimeline(repoId).catch(() => null),
        api.getOwnershipRisk(repoId).catch(() => null),
        api.getRiskGraph(repoId).catch(() => null),
        api.getFixPriority(repoId).catch(() => ({ repository_id: repoId, items: [] })),
        api.getContractConsistency(repoId).catch(() => null),
        api.getEvaluation(repoId).catch(() => null),
      ]);

      setFingerprint(fpRes);
      setPredictions(predRes);
      setTimelineData(timeRes);
      setOwnershipData(ownRes);
      setGraphData(graphRes);
      setFixPriorities(fixRes.items);
      setContractData(conRes);
      setEvalData(evalRes);
    } catch (err: unknown) {
      const msg = getErrorMessage(err, 'Error loading repository intelligence features');
      setFeaturesError(msg);
      addToast('error', msg);
    } finally {
      setIsFeaturesLoading(false);
    }
  }, [addToast]);

  const startPolling = useCallback(
    (repoId: number, repoName: string, previousSnapshotCount: number) => {
      clearPollTimer();
      pollTimerRef.current = window.setInterval(async () => {
        try {
          const updated = await api.getRepository(repoId);
          setActiveRepo(updated);
          if (updated.status === 'completed') {
            clearPollTimer();
            setIsSubmitting(false);
            setOutcomeBanner({
              outcome: updated.analysis_outcome ?? null,
              message: updated.outcome_message ?? null,
            });
            addToast('success', `Analysis completed for ${updated.name || repoName}`);
            await loadFeatures(updated.id);

            // If this repository already had >= 1 snapshot and a new snapshot was created, take user straight to comparison
            if (previousSnapshotCount >= 1 && updated.snapshot_count >= 2) {
              navigate(`/repo/${updated.id}/compare`);
            }
          } else if (updated.status === 'failed') {
            clearPollTimer();
            setIsSubmitting(false);
            addToast('error', updated.error_message || 'Analysis failed.');
          }
        } catch (err: unknown) {
          clearPollTimer();
          setIsSubmitting(false);
          setRepoError(getErrorMessage(err, 'Lost connection while polling analysis status.'));
        }
      }, 1200);
    },
    [addToast, clearPollTimer, loadFeatures, navigate]
  );

  const loadRepoAndFeatures = useCallback(
    async (repoId: number) => {
      setIsRepoLoading(true);
      setRepoError(null);
      try {
        const repoRes = await api.getRepository(repoId);
        setActiveRepo(repoRes);
        if (repoRes.status === 'completed') {
          await loadFeatures(repoRes.id);
        } else {
          clearFeatureState();
          if (repoRes.status === 'pending' || repoRes.status === 'analyzing') {
            setIsSubmitting(true);
            startPolling(repoRes.id, repoRes.name, repoRes.snapshot_count);
          }
        }
      } catch (err: unknown) {
        const msg = getErrorMessage(err, 'Failed to load repository details');
        setRepoError(msg);
        addToast('error', msg);
      } finally {
        setIsRepoLoading(false);
      }
    },
    [addToast, clearFeatureState, loadFeatures, startPolling]
  );

  const handleAnalyze = async (url: string, force = false) => {
    const onHomePage = location.pathname === '/';
    setIsSubmitting(true);
    setRepoError(null);
    setFeaturesError(null);
    setOutcomeBanner({ outcome: null, message: null });
    try {
      const initial = await api.analyzeRepository(url, force);
      const repoDetail = await api.getRepository(initial.id);
      setActiveRepo(repoDetail);

      if (initial.analysis_outcome === 'unchanged_head') {
        setIsSubmitting(false);
        setOutcomeBanner({
          outcome: initial.analysis_outcome,
          message: initial.outcome_message || 'No new commits since your last analysis',
        });
        addToast('info', initial.outcome_message || 'No new commits since your last analysis');
        if (!onHomePage) {
          navigate(`/repo/${initial.id}/overview`);
        }
        await loadFeatures(initial.id);
        return;
      }

      addToast('info', `Analysis started for ${initial.name}`);
      if (!onHomePage) {
        navigate(`/repo/${initial.id}/overview`);
      }

      if (repoDetail.status === 'completed') {
        setIsSubmitting(false);
        await loadFeatures(repoDetail.id);
      } else {
        clearFeatureState();
        startPolling(initial.id, initial.name, initial.snapshot_count);
      }
    } catch (err: unknown) {
      setIsSubmitting(false);
      const msg = getErrorMessage(err, 'Failed to initialize analysis');
      setRepoError(msg);
      addToast('error', msg);
    }
  };

  const handlePredictFile = async (targetFile: string) => {
    if (!activeRepo) return;
    setIsSubmitting(true);
    try {
      const pred = await api.predictChangeImpact(activeRepo.id, targetFile);
      setPredictions((prev) => [pred, ...prev.filter((p) => p.target_file !== pred.target_file)]);
      addToast('success', `Change impact predicted for ${pred.target_file}`);
    } catch (err: unknown) {
      addToast('error', getErrorMessage(err, 'Failed to predict change impact'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDownloadReport = () => {
    if (!activeRepo) return;
    window.open(api.getReportDownloadUrl(activeRepo.id), '_blank', 'noopener,noreferrer');
    addToast('success', 'Repository Intelligence Report downloaded');
  };

  const handleDeleteRepo = async () => {
    if (!activeRepo) return;
    const confirmed = window.confirm(
      `Delete stored analysis data, snapshots, and cloned repository folder for ${activeRepo.owner}/${activeRepo.name}?`
    );
    if (!confirmed) return;

    setIsDeleting(true);
    try {
      await api.deleteRepository(activeRepo.id);
      clearPollTimer();
      setActiveRepo(null);
      clearFeatureState();
      setOutcomeBanner({ outcome: null, message: null });
      addToast('success', `Deleted stored data for ${activeRepo.owner}/${activeRepo.name}`);
      navigate('/');
    } catch (err: unknown) {
      addToast('error', getErrorMessage(err, 'Failed to delete repository analysis'));
    } finally {
      setIsDeleting(false);
    }
  };

  const handleNewRepo = () => {
    clearPollTimer();
    setIsSubmitting(false);
    setActiveRepo(null);
    clearFeatureState();
    setRepoError(null);
    setFeaturesError(null);
    setOutcomeBanner({ outcome: null, message: null });
    navigate('/');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleOpenEvidence = (title: string, category: string, evidence: EvidenceData) => {
    setDrawerState({ isOpen: true, title, category, evidence });
  };

  const availableFiles = useMemo(() => {
    const paths = new Set<string>();
    graphData?.nodes.forEach((n) => paths.add(n.path));
    fixPriorities.forEach((f) => paths.add(f.target_path));
    predictions.forEach((p) => paths.add(p.target_file));
    return Array.from(paths).sort();
  }, [graphData, fixPriorities, predictions]);

  const activeRepoId = activeRepo?.id ?? (routeRepoId && Number.isInteger(routeRepoId) ? routeRepoId : undefined);

  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell">
        <Navbar
          activeRepo={activeRepo}
          onRefresh={() => activeRepo && void loadRepoAndFeatures(activeRepo.id)}
          onDownloadReport={handleDownloadReport}
          onDeleteRepo={() => void handleDeleteRepo()}
          isDeleting={isDeleting}
          theme={theme}
          onToggleTheme={() => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
        />

        <NavigationTabs
          currentTab={currentTab}
          repoId={activeRepoId}
          contractCount={contractData?.high_severity_count}
          criticalCount={fixPriorities.filter((i) => i.priority === 'CRITICAL').length}
          snapshotCount={activeRepo?.snapshot_count ?? 0}
        />

        <main className="app-main">
          <Suspense fallback={<PageSkeleton cards={3} />}>
            <Routes>
              <Route
                path="/"
                element={
                  <HomePage
                    activeRepo={activeRepo}
                    outcomeBanner={outcomeBanner}
                    onAnalyze={(url, force) => void handleAnalyze(url, force)}
                    isSubmitting={isSubmitting}
                  />
                }
              />
              <Route path="/repo/:id" element={<RedirectToOverview />} />
              <Route
                path="/repo/:id/:tab"
                element={
                  <RepoWorkspace
                    activeRepo={activeRepo}
                    isSubmitting={isSubmitting}
                    onAnalyze={(url, force) => void handleAnalyze(url, force)}
                    onNewRepo={handleNewRepo}
                    onPredictFile={(targetFile) => void handlePredictFile(targetFile)}
                    onViewEvidence={handleOpenEvidence}
                    fingerprint={fingerprint}
                    predictions={predictions}
                    availableFiles={availableFiles}
                    timelineData={timelineData}
                    ownershipData={ownershipData}
                    graphData={graphData}
                    fixPriorities={fixPriorities}
                    contractData={contractData}
                    evalData={evalData}
                    isRepoLoading={isRepoLoading}
                    isFeaturesLoading={isFeaturesLoading}
                    repoError={repoError}
                    featuresError={featuresError}
                    outcomeBanner={outcomeBanner}
                    loadRepoAndFeatures={loadRepoAndFeatures}
                  />
                }
              />
              <Route path="/privacy" element={<PrivacyPolicy />} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </main>

        <Footer />

        <EvidenceDrawer
          isOpen={drawerState.isOpen}
          onClose={() => setDrawerState((prev) => ({ ...prev, isOpen: false }))}
          title={drawerState.title}
          category={drawerState.category}
          evidence={drawerState.evidence}
        />

        <ToastContainer
          toasts={toasts}
          onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
        />
      </div>
    </MotionConfig>
  );
};

const RedirectToOverview: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  return <Navigate to={`/repo/${id}/overview`} replace />;
};

export default App;
