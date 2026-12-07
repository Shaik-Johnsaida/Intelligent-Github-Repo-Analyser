import React, { Suspense, lazy, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { PageSkeleton } from './PageStates';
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

const DashboardPage = lazy(() => import('../pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const ComparePage = lazy(() => import('../pages/ComparePage'));
const ChangeImpactPage = lazy(() => import('../pages/ChangeImpactPage'));
const RiskFingerprintPage = lazy(() => import('../pages/RiskFingerprintPage'));
const RiskEvolutionPage = lazy(() => import('../pages/RiskEvolutionPage'));
const OwnershipRiskPage = lazy(() => import('../pages/OwnershipRiskPage'));
const PropagationGraphPage = lazy(() => import('../pages/PropagationGraphPage'));
const FixPriorityPage = lazy(() => import('../pages/FixPriorityPage'));
const ContractConsistencyPage = lazy(() => import('../pages/ContractConsistencyPage'));
const EvaluationPage = lazy(() => import('../pages/EvaluationPage'));
const NotFound = lazy(() => import('../pages/NotFound'));

export interface RepoWorkspaceProps {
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

export const RepoWorkspace: React.FC<RepoWorkspaceProps> = ({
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
    if (Number.isInteger(parsedId) && parsedId > 0 && (!activeRepo || activeRepo.id !== parsedId)) {
      void loadRepoAndFeatures(parsedId);
    }
  }, [parsedId, activeRepo, loadRepoAndFeatures]);

  if (!Number.isInteger(parsedId) || parsedId <= 0) {
    return <NotFound />;
  }

  const activeTab = tab || 'overview';
  const retry = () => void loadRepoAndFeatures(parsedId);
  const effectiveError = repoError || featuresError;
  const featureLoading = isRepoLoading || isFeaturesLoading;

  const content = (() => {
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
            isPageLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'risk-fingerprint':
        return (
          <RiskFingerprintPage
            fingerprint={fingerprint}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'risk-evolution':
        return (
          <RiskEvolutionPage
            timelineData={timelineData}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'ownership-risk':
        return (
          <OwnershipRiskPage
            ownershipData={ownershipData}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'risk-graph':
        return (
          <PropagationGraphPage
            graphData={graphData}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'fix-priority':
        return (
          <FixPriorityPage
            items={fixPriorities}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'contract-consistency':
        return (
          <ContractConsistencyPage
            contractData={contractData}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
            onViewEvidence={onViewEvidence}
          />
        );
      case 'evaluation':
        return (
          <EvaluationPage
            evalData={evalData}
            isLoading={featureLoading}
            error={effectiveError}
            onRetry={retry}
          />
        );
      default:
        return <NotFound />;
    }
  })();

  return <Suspense fallback={<PageSkeleton cards={3} />}>{content}</Suspense>;
};
