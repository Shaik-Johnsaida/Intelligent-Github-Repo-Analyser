import { Dispatch, SetStateAction, useCallback } from 'react';
import { NavigateFunction } from 'react-router-dom';
import { api } from '../services/api';
import {
  ChangeImpactPrediction,
  ContractConsistencyResponse,
  EvaluationResponse,
  FixPriorityItem,
  OwnershipResponse,
  PropagationGraphResponse,
  RepositoryDetail,
  RiskFingerprint,
  RiskTimelineResponse,
} from '../types';
import { getErrorMessage, useAnalysisPolling } from './useAnalysisPolling';

export { getErrorMessage };

interface LoaderDeps {
  navigate: NavigateFunction;
  addToast: (type: 'success' | 'error' | 'info', text: string) => void;
  setActiveRepo: Dispatch<SetStateAction<RepositoryDetail | null>>;
  setIsSubmitting: Dispatch<SetStateAction<boolean>>;
  setIsRepoLoading: Dispatch<SetStateAction<boolean>>;
  setIsFeaturesLoading: Dispatch<SetStateAction<boolean>>;
  setRepoError: Dispatch<SetStateAction<string | null>>;
  setFeaturesError: Dispatch<SetStateAction<string | null>>;
  setOutcomeBanner: Dispatch<SetStateAction<{ outcome: string | null; message: string | null }>>;
  setFingerprint: Dispatch<SetStateAction<RiskFingerprint | null>>;
  setPredictions: Dispatch<SetStateAction<ChangeImpactPrediction[]>>;
  setTimelineData: Dispatch<SetStateAction<RiskTimelineResponse | null>>;
  setOwnershipData: Dispatch<SetStateAction<OwnershipResponse | null>>;
  setGraphData: Dispatch<SetStateAction<PropagationGraphResponse | null>>;
  setFixPriorities: Dispatch<SetStateAction<FixPriorityItem[]>>;
  setContractData: Dispatch<SetStateAction<ContractConsistencyResponse | null>>;
  setEvalData: Dispatch<SetStateAction<EvaluationResponse | null>>;
}

export function useAnalysisLoader(deps: LoaderDeps) {
  const {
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
  } = deps;

  const clearFeatureState = useCallback(() => {
    setFingerprint(null);
    setPredictions([]);
    setTimelineData(null);
    setOwnershipData(null);
    setGraphData(null);
    setFixPriorities([]);
    setContractData(null);
    setEvalData(null);
  }, [setContractData, setEvalData, setFingerprint, setFixPriorities, setGraphData, setOwnershipData, setPredictions, setTimelineData]);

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
  }, [addToast, setContractData, setEvalData, setFeaturesError, setFingerprint, setFixPriorities, setGraphData, setIsFeaturesLoading, setOwnershipData, setPredictions, setTimelineData]);

  const { clearPollTimer, startPolling } = useAnalysisPolling({
    navigate,
    addToast,
    loadFeatures,
    setActiveRepo,
    setIsSubmitting,
    setRepoError,
    setOutcomeBanner,
  });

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
    [addToast, clearFeatureState, loadFeatures, setActiveRepo, setIsRepoLoading, setIsSubmitting, setRepoError, startPolling]
  );

  return { clearPollTimer, clearFeatureState, loadFeatures, startPolling, loadRepoAndFeatures };
}
