import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './context/AuthContext';
import { LanguageProvider } from './context/LanguageContext';
import { ThemeProvider } from './context/ThemeContext';
import ErrorBoundary from './components/ErrorBoundary';
import ProtectedRoute from './components/ProtectedRoute';

import LandingPage from './pages/LandingPage';
import HowItWorksPage from './pages/HowItWorksPage';
import PublicAssistantPage from './pages/PublicAssistantPage';
import AboutPage from './pages/AboutPage';
import ResourcesPage from './pages/ResourcesPage';
import ContactPage from './pages/ContactPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import VerifyOtpPage from './pages/VerifyOtpPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import DashboardPage from './pages/DashboardPage';
import DocumentUploadPage from './pages/DocumentUploadPage';
import AssistantPage from './pages/AssistantPage';
import VoiceAssistantPage from './pages/VoiceAssistantPage';
import ChatHistoryPage from './pages/ChatHistoryPage';
import SchemesPage from './pages/SchemesPage';
import ScholarshipsPage from './pages/ScholarshipsPage';
import SchemeDetailsPage from './pages/SchemeDetailsPage';
import EligibilityWizardPage from './pages/EligibilityWizardPage';
import ApplicationPrepWorkspacePage from './pages/ApplicationPrepWorkspacePage';
import FormAssistantPage from './pages/FormAssistantPage';
import ComparePage from './pages/ComparePage';
import ProfileSettingsPage from './pages/ProfileSettingsPage';
import DocumentHistoryPage from './pages/DocumentHistoryPage';
import AdminLoginPage from './pages/AdminLoginPage';
import AdminMonitoringPage from './pages/AdminMonitoringPage';

export function AppRoutes() {
  return (
    <Routes>
      {/* 7 Public Website Pages */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/schemes" element={<SchemesPage />} />
      <Route path="/schemes/:id" element={<SchemeDetailsPage />} />
      <Route path="/how-it-works" element={<HowItWorksPage />} />
      <Route path="/ai-assistant" element={<PublicAssistantPage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/resources" element={<ResourcesPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/eligibility" element={<EligibilityWizardPage />} />
      <Route path="/compare" element={<ComparePage />} />

      {/* Auth Pages */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/verify-otp" element={<VerifyOtpPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/admin/login" element={<AdminLoginPage />} />
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <AdminMonitoringPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/monitoring"
        element={
          <ProtectedRoute>
            <AdminMonitoringPage />
          </ProtectedRoute>
        }
      />

      {/* Authenticated Citizen Workspace */}
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents/upload"
        element={
          <ProtectedRoute>
            <DocumentUploadPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents/history"
        element={
          <ProtectedRoute>
            <DocumentHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/assistant"
        element={
          <ProtectedRoute>
            <AssistantPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/voice"
        element={
          <ProtectedRoute>
            <VoiceAssistantPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/scholarships"
        element={
          <ProtectedRoute>
            <ScholarshipsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/forms"
        element={
          <ProtectedRoute>
            <FormAssistantPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/assistant/history"
        element={
          <ProtectedRoute>
            <ChatHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/schemes/:id/prepare"
        element={
          <ProtectedRoute>
            <ApplicationPrepWorkspacePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/checklist"
        element={
          <ProtectedRoute>
            <Navigate to="/schemes" replace />
          </ProtectedRoute>
        }
      />
      <Route
        path="/apply"
        element={
          <ProtectedRoute>
            <Navigate to="/schemes" replace />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <ProfileSettingsPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <LanguageProvider>
          <AuthProvider>
            <BrowserRouter>
              <Toaster
                position="top-right"
                toastOptions={{
                  style: {
                    background: '#0D4144',
                    color: '#EAF5F0',
                    borderRadius: '9999px',
                    fontSize: '13px',
                  },
                }}
              />
              <AppRoutes />
            </BrowserRouter>
          </AuthProvider>
        </LanguageProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}
