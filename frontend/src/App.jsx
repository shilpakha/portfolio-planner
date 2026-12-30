import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "./App.css";
import {
  API_BASE_URL,
  buildHeaders,
  parseResponseBody,
  reportSignedOut,
} from "./api/client";
import HeaderAndAuth from "./components/HeaderAndAuth";
import AccountPage from "./pages/AccountPage";
import { ForgotPasswordPage, ResetPasswordPage } from "./pages/PasswordPages";
import PortfolioPage from "./pages/PortfolioPage";
import ProjectionsPage from "./pages/ProjectionsPage";
import UsersPage from "./pages/UsersPage";
import RecommendationsPage from "./pages/RecommendationsPage";

export default function App() {
  const [healthStatus, setHealthStatus] = useState("loading");
  const [healthPayload, setHealthPayload] = useState(null);

  const [authHeader, setAuthHeader] = useState(
    localStorage.getItem("pp_auth_header") || ""
  );

  const [account, setAccount] = useState(null);

  const [holdings, setHoldings] = useState([]);
  const [goals, setGoals] = useState([]);
  const [plans, setPlans] = useState([]);
  const [summary, setSummary] = useState([]);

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

  const saveSession = useCallback((header) => {
    setAuthHeader(header);
    localStorage.setItem("pp_auth_header", header);
    setAccount(null);
    setHoldings([]);
    setGoals([]);
    setPlans([]);
    setSummary([]);
  }, []);

  // Look up who is signed in, including after the page is reloaded.
  useEffect(() => {
    if (!authHeader) return undefined;
    let current = true;
    fetch(`${API_BASE_URL}/api/auth/me/`, { headers: buildHeaders(authHeader) })
      .then(async (res) => {
        if (!current) return;
        if (res.status === 401) reportSignedOut(authHeader);
        else if (res.ok) {
          const data = await parseResponseBody(res);
          if (current) setAccount(data);
        }
      })
      .catch(() => {}); // Offline: the health badge already says so.
    return () => {
      current = false;
    };
  }, [authHeader]);

  useEffect(() => {
    function handleSignedOut(e) {
      // Ignore a late answer about an earlier sign-in.
      if (e.detail !== authHeader) return;
      saveSession("");
      setBanner({ type: "error", message: "Your sign-in has ended. Please sign in again." });
    }
    window.addEventListener("signed-out", handleSignedOut);
    return () => window.removeEventListener("signed-out", handleSignedOut);
  }, [authHeader, saveSession]);

  function handleSignedIn(token, username, isNew) {
    saveSession(`Token ${token}`);
    setBanner({
      type: "success",
      message: isNew ? `Welcome, ${username}. Your account is ready.` : `Signed in as ${username}.`,
    });
  }

  function handlePasswordReset(username) {
    // The server has already ended every sign-in for this account.
    saveSession("");
    setBanner({
      type: "success",
      message: `Your new password is saved. Sign in as ${username}.`,
    });
  }

  async function handleSignOut() {
    const header = authHeader;
    saveSession("");
    let ended = false;
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/logout/`, {
        method: "POST",
        headers: buildHeaders(header),
      });
      ended = res.ok || res.status === 401;
    } catch {
      // Reported below.
    }
    setBanner(
      ended
        ? { type: "success", message: "You're signed out." }
        : {
            type: "error",
            message: "You're signed out on this device, but the server couldn't be told.",
          }
    );
  }

  const accountPage = (mode) =>
    authHeader ? (
      <Navigate to="/portfolio" replace />
    ) : (
      <AccountPage key={mode} mode={mode} onSignedIn={handleSignedIn} onBanner={setBanner} />
    );

  return (
    <BrowserRouter>
      <div className="app-shell">
        <main className="app-page">
          <HeaderAndAuth
            healthStatus={healthStatus}
            healthPayload={healthPayload}
            onRefreshHealth={checkHealth}
            signedIn={Boolean(authHeader)}
            account={account}
            onSignOut={handleSignOut}
            banner={banner}
          />

          <Routes>
            <Route path="/" element={<Navigate to="/projections" replace />} />
            <Route path="/login" element={accountPage("login")} />
            <Route
              path="/forgot-password"
              element={<ForgotPasswordPage onBanner={setBanner} />}
            />
            <Route
              path="/reset-password"
              element={<ResetPasswordPage onReset={handlePasswordReset} onBanner={setBanner} />}
            />
            <Route path="/register" element={accountPage("register")} />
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
                authHeader ? (
                  <PortfolioPage
                    authHeader={authHeader}
                    busy={busy}
                    setBusy={setBusy}
                    onBanner={setBanner}
                    holdings={holdings}
                    setHoldings={setHoldings}
                    goals={goals}
                    setGoals={setGoals}
                    role={account?.role}
                    plans={plans}
                    setPlans={setPlans}
                    summary={summary}
                    setSummary={setSummary}
                  />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />
            <Route
              path="/users"
              element={
                !authHeader ? (
                  <Navigate to="/login" replace />
                ) : !account ? (
                  <p className="muted-text">Loading...</p>
                ) : account.role === "admin" ? (
                  <UsersPage authHeader={authHeader} onBanner={setBanner} />
                ) : (
                  <Navigate to="/portfolio" replace />
                )
              }
            />
            <Route path="*" element={<Navigate to="/projections" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
