import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "./App.css";
import { API_BASE_URL, parseResponseBody } from "./api/client";
import HeaderAndAuth from "./components/HeaderAndAuth";
import PortfolioPage from "./pages/PortfolioPage";
import ProjectionsPage from "./pages/ProjectionsPage";
import RecommendationsPage from "./pages/RecommendationsPage";

export default function App() {
  const [healthStatus, setHealthStatus] = useState("loading");
  const [healthPayload, setHealthPayload] = useState(null);

  const [authHeader, setAuthHeader] = useState(
    localStorage.getItem("pp_auth_header") || ""
  );

  const [holdings, setHoldings] = useState([]);
  const [goals, setGoals] = useState([]);
  const [plans, setPlans] = useState([]);

  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState({ type: "", message: "" });

  const checkHealth = useCallback(async () => {
    setHealthStatus("loading");
    try {
      const res = await fetch(`${API_BASE_URL}/api/health/`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await parseResponseBody(res);
      setHealthPayload(data);
      setHealthStatus("ok");
    } catch {
      setHealthPayload(null);
      setHealthStatus("error");
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  function handleSaveAuthHeader(val) {
    setAuthHeader(val);
    localStorage.setItem("pp_auth_header", val);
  }

  function handleClearSession() {
    handleSaveAuthHeader("");
    setHoldings([]);
    setGoals([]);
    setPlans([]);
    setBanner({ type: "success", message: "Cleared saved authorization token." });
  }

  return (
    <BrowserRouter>
      <div className="app-shell">
        <main className="app-page">
          <HeaderAndAuth
            healthStatus={healthStatus}
            healthPayload={healthPayload}
            onRefreshHealth={checkHealth}
            authHeader={authHeader}
            onSaveAuthHeader={handleSaveAuthHeader}
            onClearSession={handleClearSession}
            banner={banner}
            onBanner={setBanner}
          />

          <Routes>
            <Route path="/" element={<Navigate to="/projections" replace />} />
            <Route
              path="/projections"
              element={
                <ProjectionsPage
                  authHeader={authHeader}
                  busy={busy}
                  setBusy={setBusy}
                  onBanner={setBanner}
                />
              }
            />
            <Route
              path="/recommendations"
              element={
                <RecommendationsPage
                  authHeader={authHeader}
                  busy={busy}
                  setBusy={setBusy}
                  onBanner={setBanner}
                />
              }
            />
            <Route
              path="/portfolio"
              element={
                <PortfolioPage
                  authHeader={authHeader}
                  busy={busy}
                  setBusy={setBusy}
                  onBanner={setBanner}
                  holdings={holdings}
                  setHoldings={setHoldings}
                  goals={goals}
                  setGoals={setGoals}
                  plans={plans}
                  setPlans={setPlans}
                />
              }
            />
            <Route path="*" element={<Navigate to="/projections" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}