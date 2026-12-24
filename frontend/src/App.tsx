import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { LoginPage } from "./pages/LoginPage";
import { ModulePlaceholderPage } from "./pages/ModulePlaceholderPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SettingsPage } from "./pages/SettingsPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route
            path="/datasets"
            element={
              <ModulePlaceholderPage
                title="Datasets"
                phase="Phase 2"
                description="CSV, XLSX, and JSON upload with validation, external file storage, and dataset preview will be implemented in Phase 2."
              />
            }
          />
          <Route
            path="/profiling"
            element={
              <ModulePlaceholderPage
                title="Profiling"
                phase="Phase 3"
                description="Automated dataset summaries and column-level statistical profiling will be implemented in Phase 3."
              />
            }
          />
          <Route
            path="/quality"
            element={
              <ModulePlaceholderPage
                title="Quality"
                phase="Phase 4–5"
                description="Five-dimension quality scoring and rule-based validation will be implemented in Phases 4 and 5."
              />
            }
          />
          <Route
            path="/anomalies"
            element={
              <ModulePlaceholderPage
                title="Anomalies"
                phase="Phase 6 & 8"
                description="Statistical anomaly detection (IQR, Z-Score) and Isolation Forest will be implemented in Phases 6 and 8."
              />
            }
          />
          <Route
            path="/drift"
            element={
              <ModulePlaceholderPage
                title="Drift"
                phase="Phase 9"
                description="Schema change detection and distribution drift analysis (PSI, KS, Chi-Square, JS) will be implemented in Phase 9."
              />
            }
          />
          <Route
            path="/issues"
            element={
              <ModulePlaceholderPage
                title="Issues"
                phase="Phase 7 & 11"
                description="Issue tracking, investigation evidence, and feedback workflows will be implemented in Phases 7 and 11."
              />
            }
          />
          <Route
            path="/reports"
            element={
              <ModulePlaceholderPage
                title="Reports"
                phase="Phase 12"
                description="Exportable PDF, CSV, and JSON reports will be implemented in Phase 12."
              />
            }
          />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
