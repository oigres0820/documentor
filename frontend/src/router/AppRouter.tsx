import { Navigate, Route, Routes } from "react-router-dom";
import { AuthLayout } from "../layouts/AuthLayout";
import { MainLayout } from "../layouts/MainLayout";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { LoginView } from "../views/LoginView";
import { RegisterView } from "../views/RegisterView";
import { DashboardView } from "../views/DashboardView";
import { UploadView } from "../views/UploadView";
import { DocumentDetailView } from "../views/DocumentDetailView";
import { ChatView } from "../views/ChatView";
import { ReviewView } from "../views/ReviewView";
import { PreviewView } from "../views/PreviewView";
import { DownloadView } from "../views/DownloadView";

export function AppRouter() {
  return (
    <Routes>
      <Route element={<AuthLayout />}>
        <Route path="/login" element={<LoginView />} />
        <Route path="/register" element={<RegisterView />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route element={<MainLayout />}>
          <Route path="/dashboard" element={<DashboardView />} />
          <Route path="/documents/new" element={<UploadView />} />
          <Route path="/documents/:documentId" element={<DocumentDetailView />} />
          <Route path="/documents/:documentId/sections/:sectionId/chat" element={<ChatView />} />
          <Route path="/documents/:documentId/sections/:sectionId/review" element={<ReviewView />} />
          <Route path="/documents/:documentId/preview" element={<PreviewView />} />
          <Route path="/documents/:documentId/download" element={<DownloadView />} />
        </Route>
      </Route>

      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
