import { Dispatch, SetStateAction } from 'react';
import { NavigateFunction } from 'react-router-dom';
import { api } from '../services/api';
import { ChangeImpactPrediction, RepositoryDetail } from '../types';
import { getErrorMessage } from './useAnalysisPolling';

interface RepoActionDeps {
  activeRepo: RepositoryDetail | null;
  navigate: NavigateFunction;
  addToast: (type: 'success' | 'error' | 'info', text: string) => void;
  clearPollTimer: () => void;
  clearFeatureState: () => void;
  setActiveRepo: Dispatch<SetStateAction<RepositoryDetail | null>>;
  setPredictions: Dispatch<SetStateAction<ChangeImpactPrediction[]>>;
  setIsSubmitting: Dispatch<SetStateAction<boolean>>;
  setIsDeleting: Dispatch<SetStateAction<boolean>>;
  setOutcomeBanner: Dispatch<SetStateAction<{ outcome: string | null; message: string | null }>>;
}

export function useRepoActions({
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
}: RepoActionDeps) {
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

  return { handlePredictFile, handleDownloadReport, handleDeleteRepo };
}
