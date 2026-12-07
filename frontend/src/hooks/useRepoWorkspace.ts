import { useCallback, useEffect, useMemo, useState } from 'react';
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
import { getErrorMessage, useAnalysisLoader } from './useAnalysisLoader';
import { useRepoActions } from './useRepoActions';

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

  const addToast = useCallback((type: 'success' | 'error' | 'info', text: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, text }]);
    window.setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 4500);
  }, []);

  const { clearPollTimer, clearFeatureState, loadFeatures, startPolling, loadRepoAndFeatures } = useAnalysisLoader({
    navigate,
    addToast,
    setActiveRepo,
    setIsSubmitting,
    setIsRepoLoading,
    setIsFeaturesLoading,
    setRepoError,
    setFeaturesError,
    setOutcomeBanner,
    setFingerprint,
    setPredictions,
    setTimelineData,
    setOwnershipData,
    setGraphData,
    setFixPriorities,
    setContractData,
    setEvalData,
  });

  const { handlePredictFile, handleDownloadReport, handleDeleteRepo } = useRepoActions({
    activeRepo,
    navigate,
    addToast,
    clearPollTimer,
    clearFeatureState,
    setActiveRepo,
    setPredictions,
    setIsSubmitting,
    setIsDeleting,
    setOutcomeBanner,
  });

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
