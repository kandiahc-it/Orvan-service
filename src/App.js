import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import Login from './pages/Login';
import Register from './pages/Register';
import GuidePage from './pages/GuidePage';
import InfoPage from './pages/InfoPage';
import DashboardLayout from './pages/DashboardLayout';
import DashboardHome from './pages/DashboardHome';
import AIEmployeeDesigner from './pages/AIEmployeeDesigner';
import DocumentsManager from './pages/DocumentsManager';
import LiveChatSimulator from './pages/LiveChatSimulator';
import SupportInbox from './pages/SupportInbox';
import KnowledgeGaps from './pages/KnowledgeGaps';
import Settings from './pages/Settings';

// Protected Route Guard
function ProtectedRoute({ children }) {
  const token = localStorage.getItem('orvan_token');
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public Welcome / Landing Page */}
        <Route path="/" element={<LandingPage />} />

        {/* Public Guide, FAQs, Company & Legal Pages */}
        <Route path="/guide" element={<GuidePage />} />
        <Route path="/about" element={<InfoPage pageKey="about" />} />
        <Route path="/blog" element={<InfoPage pageKey="blog" />} />
        <Route path="/careers" element={<InfoPage pageKey="careers" />} />
        <Route path="/contact" element={<InfoPage pageKey="contact" />} />
        <Route path="/privacy" element={<InfoPage pageKey="privacy" />} />
        <Route path="/terms" element={<InfoPage pageKey="terms" />} />
        <Route path="/security" element={<InfoPage pageKey="security" />} />

        {/* Tenant Auth & Onboarding */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Tenant-Isolated Enterprise Dashboard */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<DashboardHome />} />
          <Route path="simulator" element={<LiveChatSimulator />} />
          <Route path="ai-employee" element={<AIEmployeeDesigner />} />
          <Route path="documents" element={<DocumentsManager />} />
          <Route path="inbox" element={<SupportInbox />} />
          <Route path="knowledge-gaps" element={<KnowledgeGaps />} />
          <Route path="settings" element={<Settings />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
