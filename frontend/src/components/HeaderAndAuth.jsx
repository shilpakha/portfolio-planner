import { useState } from "react";
import { NavLink } from "react-router-dom";
import { API_BASE_URL, parseResponseBody } from "../api/client";

export default function HeaderAndAuth({
  healthStatus,
  healthPayload,
  onRefreshHealth,
  authHeader,
  onSaveAuthHeader,
  onClearSession,
  banner,
  onBanner,
}) {
  const [loginForm, setLoginForm] = useState({ username: "", password: "" });
  const [loggingIn, setLoggingIn] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setLoggingIn(true);
    onBanner({ type: "", message: "" });
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/token/`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(loginForm),
      });
      const data = await parseResponseBody(res);
      if (!res.ok || !data.token) {
        throw new Error(
          data.detail ||
            data.non_field_errors?.[0] ||
            `Login failed (HTTP ${res.status})`
        );
      }
      onSaveAuthHeader(`Token ${data.token}`);
      setLoginForm((prev) => ({ ...prev, password: "" }));
      onBanner({
        type: "success",
        message: `Signed in as ${loginForm.username}. Authorization token saved.`,
      });
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setLoggingIn(false);
    }
  }

  const healthDotClass =
    healthStatus === "ok"
      ? "health-dot health-dot--ok"
      : healthStatus === "error"
      ? "health-dot health-dot--error"
      : "health-dot";

  return (
    <>
      <header className="app-header">
        <div>
          <span className="app-kicker">WEALTH &amp; GOAL WORKSPACE</span>
          <h1 className="app-title">Portfolio &amp; Financial Planner</h1>
          <p className="app-subtitle">
            API endpoint: <code className="inline-code">{API_BASE_URL}</code>
          </p>
        </div>

        <div className="health-pill">
          <span className={healthDotClass} />
          <span className="health-text">
            {healthStatus === "loading" && "Checking API..."}
            {healthStatus === "ok" &&
              `API Online · ${healthPayload?.service || "v1"}`}
            {healthStatus === "error" && "API Offline"}
          </span>
          <button type="button" onClick={onRefreshHealth} className="btn-ghost">
            Refresh
          </button>
        </div>
      </header>

      <section className="auth-card">
        <form onSubmit={handleLogin} className="login-row">
          <input
            type="text"
            placeholder="Username"
            value={loginForm.username}
            onChange={(e) =>
              setLoginForm({ ...loginForm, username: e.target.value })
            }
            className="field-input login-input"
            required
          />
          <input
            type="password"
            placeholder="Password"
            value={loginForm.password}
            onChange={(e) =>
              setLoginForm({ ...loginForm, password: e.target.value })
            }
            className="field-input login-input"
            required
          />
          <button type="submit" disabled={loggingIn} className="btn-primary">
            {loggingIn ? "Signing In..." : "Sign In"}
          </button>
          {authHeader && (
            <button
              type="button"
              onClick={onClearSession}
              className="btn-secondary"
            >
              Clear Token
            </button>
          )}
        </form>

        <label className="auth-label">
          <span>Authorization Token</span>
          <input
            type="text"
            placeholder="Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
            value={authHeader}
            onChange={(e) => onSaveAuthHeader(e.target.value)}
            className="auth-input"
          />
        </label>
        <span className="auth-hint">
          Sign in with a Django user account to auto-fill{" "}
          <code className="inline-code">Token &lt;key&gt;</code>, or paste a token
          directly for <code className="inline-code">/api/portfolio/*</code>.
        </span>
      </section>

      <nav className="tab-bar" aria-label="Dashboard pages">
        <NavLink
          to="/projections"
          className={({ isActive }) =>
            `tab-btn ${isActive ? "tab-btn--active" : ""}`
          }
        >
          Goal &amp; Retirement Projections
        </NavLink>
        <NavLink
          to="/recommendations"
          className={({ isActive }) =>
            `tab-btn ${isActive ? "tab-btn--active" : ""}`
          }
        >
          5-Tier Recommendation Preview
        </NavLink>
        <NavLink
          to="/portfolio"
          className={({ isActive }) =>
            `tab-btn ${isActive ? "tab-btn--active" : ""}`
          }
        >
          Portfolio Holdings &amp; Plans
        </NavLink>
      </nav>

      {banner.message && (
        <div
          role="status"
          className={`banner ${
            banner.type === "error" ? "banner--error" : "banner--success"
          }`}
        >
          {banner.message}
        </div>
      )}
    </>
  );
}