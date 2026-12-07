import React, { Suspense, lazy, useEffect } from 'react';
import { Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { Navbar } from './components/Navbar';
import { NavigationTabs } from './components/NavigationTabs';
import { Footer } from './components/Footer';
import { EvidenceDrawer } from './components/EvidenceDrawer';
import { ToastContainer } from './components/Toast';
import { PageSkeleton } from './components/PageStates';
import { RepoWorkspace } from './components/RepoWorkspace';
import { ROUTE_DESCRIPTIONS, ROUTE_TITLES, resolveCurrentTab } from './config/routes';
import { useRepoWorkspace } from './hooks/useRepoWorkspace';

const HomePage = lazy(() => import('./pages/HomePage').then((m) => ({ default: m.HomePage })));
const PrivacyPolicy = lazy(() => import('./pages/PrivacyPolicy'));
const TermsPage = lazy(() => import('./pages/TermsPage'));
const NotFound = lazy(() => import('./pages/NotFound'));

const RedirectToOverview: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  return <Navigate to={`/repo/${id}/overview`} replace />;
};

export const App: React.FC = () => {
  const location = useLocation();
  const ws = useRepoWorkspace();
  const { routeRepoId, currentTab } = resolveCurrentTab(location.pathname);

  useEffect(() => {
    document.title =
      location.pathname === '/'
        ? 'Intelligent GitHub Repository Analyzer'
        : ROUTE_TITLES[currentTab] || '404 - Page Not Found | Repository Intelligence';
    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) {
      metaDesc.setAttribute(
        'content',
        ROUTE_DESCRIPTIONS[currentTab] || 'Smart GitHub repository code and risk analyzer.'
      );
    }
  }, [currentTab, location.pathname]);

  const activeRepoId =
    ws.activeRepo?.id ?? (routeRepoId && Number.isInteger(routeRepoId) ? routeRepoId : undefined);

  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell">
        <Navbar
          activeRepo={ws.activeRepo}
          onRefresh={() => ws.activeRepo && void ws.loadRepoAndFeatures(ws.activeRepo.id)}
          onDownloadReport={ws.handleDownloadReport}
          onDeleteRepo={() => void ws.handleDeleteRepo()}
          isDeleting={ws.isDeleting}
          theme={ws.theme}
          onToggleTheme={() => ws.setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
        />

        <NavigationTabs
          currentTab={currentTab}
          repoId={activeRepoId}
          contractCount={ws.contractData?.high_severity_count}
          criticalCount={ws.fixPriorities.filter((i) => i.priority === 'CRITICAL').length}
          snapshotCount={ws.activeRepo?.snapshot_count ?? 0}
        />

        <main className="app-main">
          <Suspense fallback={<PageSkeleton cards={3} />}>
            <Routes>
              <Route
                path="/"
                element={
                  <HomePage
                    activeRepo={ws.activeRepo}
                    outcomeBanner={ws.outcomeBanner}
                    onAnalyze={(url, force) => void ws.handleAnalyze(url, force)}
                    isSubmitting={ws.isSubmitting}
                  />
                }
              />
              <Route path="/repo/:id" element={<RedirectToOverview />} />
              <Route
                path="/repo/:id/:tab"
                element={
                  <RepoWorkspace
                    activeRepo={ws.activeRepo}
                    isSubmitting={ws.isSubmitting}
                    onAnalyze={(url, force) => void ws.handleAnalyze(url, force)}
                    onNewRepo={ws.handleNewRepo}
                    onPredictFile={(targetFile) => void ws.handlePredictFile(targetFile)}
                    onViewEvidence={ws.handleOpenEvidence}
                    fingerprint={ws.fingerprint}
                    predictions={ws.predictions}
                    availableFiles={ws.availableFiles}
                    timelineData={ws.timelineData}
                    ownershipData={ws.ownershipData}
                    graphData={ws.graphData}
                    fixPriorities={ws.fixPriorities}
                    contractData={ws.contractData}
                    evalData={ws.evalData}
                    isRepoLoading={ws.isRepoLoading}
                    isFeaturesLoading={ws.isFeaturesLoading}
                    repoError={ws.repoError}
                    featuresError={ws.featuresError}
                    outcomeBanner={ws.outcomeBanner}
                    loadRepoAndFeatures={ws.loadRepoAndFeatures}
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
          isOpen={ws.drawerState.isOpen}
          onClose={() => ws.setDrawerState((prev) => ({ ...prev, isOpen: false }))}
          title={ws.drawerState.title}
          category={ws.drawerState.category}
          evidence={ws.drawerState.evidence}
        />

        <ToastContainer
          toasts={ws.toasts}
          onDismiss={(id) => ws.setToasts((prev) => prev.filter((t) => t.id !== id))}
        />
      </div>
    </MotionConfig>
  );
};

export default App;
