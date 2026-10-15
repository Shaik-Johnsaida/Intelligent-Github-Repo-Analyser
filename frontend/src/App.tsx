import React, { useState, useEffect, useCallback } from 'react';
import { Navbar } from './components/Navbar';
import { NavigationTabs } from './components/NavigationTabs';
import { Footer } from './components/Footer';
import { EvidenceDrawer } from './components/EvidenceDrawer';
import { ToastContainer, ToastMessage } from './components/Toast';
import { Overview } from './pages/Overview';
import { ChangeImpactPage } from './pages/ChangeImpactPage';
import { RiskFingerprintPage } from './pages/RiskFingerprintPage';
import { RiskEvolutionPage } from './pages/RiskEvolutionPage';
import { OwnershipRiskPage } from './pages/OwnershipRiskPage';
import { PropagationGraphPage } from './pages/PropagationGraphPage';
import { FixPriorityPage } from './pages/FixPriorityPage';
import { ContractConsistencyPage } from './pages/ContractConsistencyPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { PrivacyPolicy } from './pages/PrivacyPolicy';
import { TermsPage } from './pages/TermsPage';
import { NotFound } from './pages/NotFound';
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
  EvaluationResponse
} from './types';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<string>('overview');
  const [activeRepo, setActiveRepo] = useState<RepositoryDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  // 7 Features state
  const [fingerprint, setFingerprint] = useState<RiskFingerprint | null>(null);
  const [predictions, setPredictions] = useState<ChangeImpactPrediction[]>([]);
  const [timelineData, setTimelineData] = useState<RiskTimelineResponse | null>(null);
  const [ownershipData, setOwnershipData] = useState<OwnershipResponse | null>(null);
  const [graphData, setGraphData] = useState<PropagationGraphResponse | null>(null);
  const [fixPriorities, setFixPriorities] = useState<FixPriorityItem[]>([]);
  const [contractData, setContractData] = useState<ContractConsistencyResponse | null>(null);
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);

  // Evidence Drawer state
  const [drawerState, setDrawerState] = useState<{
    isOpen: boolean;
    title: string;
    category: string;
    evidence: any;
  }>({ isOpen: false, title: '', category: '', evidence: null });

  const addToast = (type: 'success' | 'error' | 'info', text: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts(prev => [...prev, { id, type, text }]);
    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id));
    }, 4500);
  };

  // Rule 18: Fix dynamic page titles
  useEffect(() => {
    const titles: Record<string, string> = {
      overview: 'Overview | Repository Intelligence',
      'change-impact': 'Change Impact Prediction | Repo Intel',
      'risk-fingerprint': 'Risk Fingerprint | Repo Intel',
      'risk-evolution': 'Risk Evolution & Root Causes | Repo Intel',
      'ownership-risk': 'Knowledge Concentration & Ownership | Repo Intel',
      'risk-graph': 'Risk Propagation Graph | Repo Intel',
      'fix-priority': 'Multi-Signal Fix Priority | Repo Intel',
      'contract-consistency': 'Contract Consistency Engine | Repo Intel',
      evaluation: 'Model Evaluation & Ablation | Repo Intel',
      privacy: 'Privacy Policy | Repo Intel',
      terms: 'Terms & Conditions | Repo Intel',
    };
    document.title = titles[currentTab] || 'Intelligent GitHub Repository Analyzer';
  }, [currentTab]);

  const loadRepoData = useCallback(async (repoId: number) => {
    try {
      const [repoRes, fpRes, predRes, timeRes, ownRes, graphRes, fixRes, conRes, evalRes] = await Promise.all([
        api.getRepository(repoId),
        api.getRiskFingerprint(repoId).catch(() => null),
        api.getChangeImpactPredictions(repoId).catch(() => []),
        api.getRiskTimeline(repoId).catch(() => null),
        api.getOwnershipRisk(repoId).catch(() => null),
        api.getRiskGraph(repoId).catch(() => null),
        api.getFixPriority(repoId).catch(() => ({ repository_id: repoId, items: [] })),
        api.getContractConsistency(repoId).catch(() => null),
        api.getEvaluation(repoId).catch(() => null)
      ]);

      setActiveRepo(repoRes);
      setFingerprint(fpRes);
      setPredictions(predRes);
      setTimelineData(timeRes);
      setOwnershipData(ownRes);
      setGraphData(graphRes);
      setFixPriorities(fixRes.items);
      setContractData(conRes);
      setEvalData(evalRes);
    } catch (err: any) {
      addToast('error', err.message || 'Error loading repository intelligence');
    }
  }, []);

  const handleAnalyze = async (url: string) => {
    setIsLoading(true);
    try {
      const initial = await api.analyzeRepository(url);
      addToast('info', `Analysis started for ${initial.name}`);
      const repoDetail = await api.getRepository(initial.id);
      setActiveRepo(repoDetail);

      // Poll until completion
      const interval = setInterval(async () => {
        try {
          const updated = await api.getRepository(initial.id);
          setActiveRepo(updated);
          if (updated.status === 'completed') {
            clearInterval(interval);
            setIsLoading(false);
            addToast('success', `Analysis successfully completed for ${updated.name}`);
            loadRepoData(updated.id);
          } else if (updated.status === 'failed') {
            clearInterval(interval);
            setIsLoading(false);
            addToast('error', `Analysis failed: ${updated.error_message || 'Unknown error'}`);
          }
        } catch {
          clearInterval(interval);
          setIsLoading(false);
        }
      }, 2500);
    } catch (err: any) {
      setIsLoading(false);
      addToast('error', err.message || 'Failed to initialize analysis');
    }
  };

  const handlePredictFile = async (targetFile: string) => {
    if (!activeRepo) return;
    setIsLoading(true);
    try {
      const pred = await api.predictChangeImpact(activeRepo.id, targetFile);
      setPredictions(prev => [pred, ...prev.filter(p => p.target_file !== pred.target_file)]);
      addToast('success', `Change impact predicted for ${pred.target_file}`);
    } catch (err: any) {
      addToast('error', err.message || 'Failed to predict change impact');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDownloadReport = () => {
    if (!activeRepo) return;
    window.open(api.getReportDownloadUrl(activeRepo.id), '_blank');
    addToast('success', 'Repository Intelligence Report downloaded');
  };

  const handleOpenEvidence = (title: string, category: string, evidence: any) => {
    setDrawerState({ isOpen: true, title, category, evidence });
  };

  // Check initial repos on mount
  useEffect(() => {
    api.listRepositories().then(repos => {
      if (repos.length > 0) {
        loadRepoData(repos[0].id);
      }
    }).catch(() => {});
  }, [loadRepoData]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', backgroundColor: 'var(--bg-main)' }}>
      <Navbar
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        activeRepo={activeRepo}
        onRefresh={() => activeRepo && loadRepoData(activeRepo.id)}
        onDownloadReport={handleDownloadReport}
      />

      <NavigationTabs
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        contractCount={contractData?.high_severity_count}
        criticalCount={fixPriorities.filter(i => i.priority === 'CRITICAL').length}
      />

      <main style={{ maxWidth: '1440px', width: '100%', margin: '0 auto', padding: '32px 24px', flex: 1 }}>
        {currentTab === 'overview' && (
          <Overview repo={activeRepo} onAnalyze={handleAnalyze} isLoading={isLoading} setCurrentTab={setCurrentTab} />
        )}
        {currentTab === 'change-impact' && (
          <ChangeImpactPage predictions={predictions} onPredict={handlePredictFile} isLoading={isLoading} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'risk-fingerprint' && (
          <RiskFingerprintPage fingerprint={fingerprint} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'risk-evolution' && (
          <RiskEvolutionPage timelineData={timelineData} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'ownership-risk' && (
          <OwnershipRiskPage ownershipData={ownershipData} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'risk-graph' && (
          <PropagationGraphPage graphData={graphData} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'fix-priority' && (
          <FixPriorityPage items={fixPriorities} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'contract-consistency' && (
          <ContractConsistencyPage contractData={contractData} onViewEvidence={handleOpenEvidence} />
        )}
        {currentTab === 'evaluation' && (
          <EvaluationPage evalData={evalData} />
        )}
        {currentTab === 'privacy' && (
          <PrivacyPolicy onBack={() => setCurrentTab('overview')} />
        )}
        {currentTab === 'terms' && (
          <TermsPage onBack={() => setCurrentTab('overview')} />
        )}
        {!['overview', 'change-impact', 'risk-fingerprint', 'risk-evolution', 'ownership-risk', 'risk-graph', 'fix-priority', 'contract-consistency', 'evaluation', 'privacy', 'terms'].includes(currentTab) && (
          <NotFound onGoHome={() => setCurrentTab('overview')} />
        )}
      </main>

      <Footer setCurrentTab={setCurrentTab} />

      <EvidenceDrawer
        isOpen={drawerState.isOpen}
        onClose={() => setDrawerState(prev => ({ ...prev, isOpen: false }))}
        title={drawerState.title}
        category={drawerState.category}
        evidence={drawerState.evidence}
      />

      <ToastContainer toasts={toasts} onDismiss={(id) => setToasts(prev => prev.filter(t => t.id !== id))} />
    </div>
  );
};

export default App;
