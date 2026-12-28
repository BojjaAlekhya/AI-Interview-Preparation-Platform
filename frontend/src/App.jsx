import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { LoadingSpinner } from "./components/UIStates";
import { AuthProvider, useAuth } from "./context/AuthContext";
import CodingPracticePage from "./pages/CodingPracticePage";
import DashboardPage from "./pages/DashboardPage";
import HrInterviewPage from "./pages/HrInterviewPage";
import InterviewHistoryPage from "./pages/InterviewHistoryPage";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import MockInterviewPage from "./pages/MockInterviewPage";
import ModulesPage from "./pages/ModulesPage";
import PerformanceAnalyticsPage from "./pages/PerformanceAnalyticsPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import ResumeAnalysisPage from "./pages/ResumeAnalysisPage";
import TechnicalInterviewPage from "./pages/TechnicalInterviewPage";

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingSpinner label="Verifying your session..." />
      </div>
    );
  }
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route path="/modules" element={<ModulesPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/technical" element={<TechnicalInterviewPage />} />
            <Route path="/hr" element={<HrInterviewPage />} />
            <Route path="/mock-interview" element={<MockInterviewPage />} />
            <Route path="/history" element={<InterviewHistoryPage />} />
            <Route path="/resume" element={<ResumeAnalysisPage />} />
            <Route path="/coding" element={<CodingPracticePage />} />
            <Route path="/analytics" element={<PerformanceAnalyticsPage />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
