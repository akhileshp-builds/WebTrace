import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import Navbar from './components/layout/Navbar';
import Footer from './components/layout/Footer';
import SpiderNetBackground from './components/common/SpiderNetBackground';

import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import SiteExplorer from './pages/SiteExplorer';
import SnapshotViewer from './pages/SnapshotViewer';
import ComparePage from './pages/ComparePage';
import MonitoringDashboard from './pages/MonitoringDashboard';
import UserDashboard from './pages/UserDashboard';
import SavedSnapshots from './pages/SavedSnapshots';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';
import NotFoundPage from './pages/NotFoundPage';
import ContentIntelligence from './pages/ContentIntelligence';
import DuplicateContent from './pages/DuplicateContent';
import PlagiarismChecker from './pages/PlagiarismChecker';
import KeywordIntelligence from './pages/KeywordIntelligence';
import ContentQualityAudit from './pages/ContentQualityAudit';
import ContentEvolution from './pages/ContentEvolution';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <div className="relative min-h-screen flex flex-col bg-[#09090B] text-white">
            <SpiderNetBackground />
            <div className="relative z-10 flex flex-col min-h-screen">
              <Navbar />
              <div className="flex-1">
                <Routes>
                  <Route path="/" element={<HomePage />} />
                  <Route path="/login" element={<LoginPage />} />
                  <Route path="/register" element={<RegisterPage />} />
                  <Route path="/explore/:websiteId" element={<SiteExplorer />} />
                  <Route path="/content" element={<ContentIntelligence />} />
                  <Route path="/content/duplicates" element={<DuplicateContent />} />
                  <Route path="/content/plagiarism" element={<PlagiarismChecker />} />
                  <Route path="/content/keywords" element={<KeywordIntelligence />} />
                  <Route path="/content/quality" element={<ContentQualityAudit />} />
                  <Route path="/content/evolution" element={<ContentEvolution />} />
                  <Route path="/snapshots/:id" element={<SnapshotViewer />} />
                  <Route path="/compare" element={<ComparePage />} />
                  <Route path="/monitoring" element={<MonitoringDashboard />} />
                  <Route path="/dashboard" element={<UserDashboard />} />
                  <Route path="/dashboard/saved" element={<SavedSnapshots />} />
                  <Route path="/dashboard/reports" element={<ReportsPage />} />
                  <Route path="/dashboard/settings" element={<SettingsPage />} />
                  <Route path="*" element={<NotFoundPage />} />
                </Routes>
              </div>
              <Footer />
            </div>
          </div>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
