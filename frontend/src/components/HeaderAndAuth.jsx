import { Link, NavLink } from "react-router-dom";
import { API_BASE_URL } from "../api/client";
import ThemeToggle from "./ThemeToggle";

export default function HeaderAndAuth({
  healthStatus,
  healthPayload,
  onRefreshHealth,
  signedIn,
  account,
  onSignOut,
  banner,
}) {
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

        <div className="header-tools">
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
          <ThemeToggle />
        </div>
      </header>

      <section className="auth-card account-bar" aria-label="Account">
        {signedIn ? (
          <>
            <span>
              Signed in{account && " as "}
              {account && <strong>{account.username}</strong>}
              {account && <span className="role-chip">{account.role}</span>}
            </span>
            <button type="button" onClick={onSignOut} className="btn-secondary">
              Sign out
            </button>
          </>
        ) : (
          <>
            <span>Sign in to save holdings, goals and plans.</span>
            <span className="account-links">
              <Link to="/login" className="btn-secondary">
                Sign in
              </Link>
              <Link to="/register" className="btn-primary">
                Register
              </Link>
            </span>
          </>
        )}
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
        {account?.role === "admin" && (
          <NavLink
            to="/users"
            className={({ isActive }) =>
              `tab-btn ${isActive ? "tab-btn--active" : ""}`
            }
          >
            Users
          </NavLink>
        )}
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
