import { Dispatch, SetStateAction, useCallback, useEffect, useRef } from 'react';
import { NavigateFunction } from 'react-router-dom';
import { api } from '../services/api';
import { RepositoryDetail } from '../types';

export function getErrorMessage(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

interface PollingDeps {
  navigate: NavigateFunction;
  addToast: (type: 'success' | 'error' | 'info', text: string) => void;
  loadFeatures: (repoId: number) => Promise<void>;
  setActiveRepo: Dispatch<SetStateAction<RepositoryDetail | null>>;
  setIsSubmitting: Dispatch<SetStateAction<boolean>>;
  setRepoError: Dispatch<SetStateAction<string | null>>;
  setOutcomeBanner: Dispatch<SetStateAction<{ outcome: string | null; message: string | null }>>;
}

export function useAnalysisPolling({
  navigate,
  addToast,
  loadFeatures,
  setActiveRepo,
  setIsSubmitting,
  setRepoError,
  setOutcomeBanner,
}: PollingDeps) {
  const pollTimerRef = useRef<number | null>(null);

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  useEffect(() => () => clearPollTimer(), [clearPollTimer]);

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
    [addToast, clearPollTimer, loadFeatures, navigate, setActiveRepo, setIsSubmitting, setOutcomeBanner, setRepoError]
  );

  return { clearPollTimer, startPolling };
}
