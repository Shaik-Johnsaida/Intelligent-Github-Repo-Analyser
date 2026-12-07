import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ToastMessage } from '../components/Toast';
import { api } from '../services/api';
import {
  ChangeImpactPrediction,
  ContractConsistencyResponse,
  EvaluationResponse,
  EvidenceData,
  FixPriorityItem,
  OwnershipResponse,
  PropagationGraphResponse,
  RepositoryDetail,
  RiskFingerprint,
  RiskTimelineResponse,
} from '../types';

function getErrorMessage(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

export function useRepoWorkspace() {
  const navigate = useNavigate();
  const location = useLocation();

  const [theme, setTheme] = useState<'dark' | 'light'>(() =>
    window.localStorage.getItem('repo_intel_theme') === 'light' ? 'light' : 'dark'
  );

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    window.localStorage.setItem('repo_intel_theme', theme);
  }, [theme]);

  const [activeRepo, setActiveRepo] = useState<RepositoryDetail | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isRepoLoading, setIsRepoLoading] = useState(false);
  const [isFeaturesLoading, setIsFeaturesLoading] = useState(false);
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

  useEffect(() => () => clearPollTimer(), [clearPollTimer]);

  const addToast = useCallback((type: 'success' | 'error' | 'info', text: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, text }]);
    window.setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 4500);
  }, []);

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
        if (!onHomePage) navigate(`/repo/${initial.id}/overview`);
        await loadFeatures(initial.id);
        return;
      }

      addToast('info', `Analysis started for ${initial.name}`);
      if (!onHomePage) navigate(`/repo/${initial.id}/overview`);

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

  return {
    theme,
    setTheme,
    activeRepo,
    isSubmitting,
    isDeleting,
    isRepoLoading,
    isFeaturesLoading,
    repoError,
    featuresError,
    outcomeBanner,
    toasts,
    setToasts,
    fingerprint,
    predictions,
    availableFiles,
    timelineData,
    ownershipData,
    graphData,
    fixPriorities,
    contractData,
    evalData,
    drawerState,
    setDrawerState,
    loadRepoAndFeatures,
    handleAnalyze,
    handlePredictFile,
    handleDownloadReport,
    handleDeleteRepo,
    handleNewRepo,
    handleOpenEvidence,
  };
}
