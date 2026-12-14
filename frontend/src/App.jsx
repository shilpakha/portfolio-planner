import { useCallback, useEffect, useState } from "react";
import "./App.css";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const TIERS = [
  "stock_only",
  "mutual_fund_only",
  "combined",
  "locked",
  "customized",
];

const TIER_LABELS = {
  stock_only: "Stock Only",
  mutual_fund_only: "Mutual Fund Only",
  combined: "Combined Core",
  locked: "Locked Policy",
  customized: "Customized",
};

const ASSET_CLASSES = ["equity", "mutual_fund", "debt", "cash"];

const ASSET_COLORS = {
  equity: "#4f46e5",
  mutual_fund: "#0ea5e9",
  debt: "#10b981",
  cash: "#f59e0b",
};

async function parseResponseBody(res) {
  const rawText = await res.text();
  if (!rawText) return {};
  try {
    return JSON.parse(rawText);
  } catch {
    return { detail: rawText };
  }
}

function extractList(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.results)) return payload.results;
  return [];
}

export default function App() {
  const [activeTab, setActiveTab] = useState("projections");
  const [healthStatus, setHealthStatus] = useState("loading");
  const [healthPayload, setHealthPayload] = useState(null);

  const [authHeader, setAuthHeader] = useState(
    localStorage.getItem("pp_auth_header") || ""
  );

  // --- 1. Goal & Retirement Projection State ---
  const [goalForm, setGoalForm] = useState({
    current_amount: "150000",
    monthly_contribution: "15000",
    target_amount: "2500000",
    annual_return_pct: "11.5",
    years_to_goal: "8",
  });
  const [goalResult, setGoalResult] = useState(null);

  const [retireForm, setRetireForm] = useState({
    current_age: "32",
    retirement_age: "60",
    retirement_horizon_years: "25",
    current_savings: "800000",
    monthly_investment: "25000",
    annual_return_pct: "11.0",
    desired_monthly_retirement_expense_today: "60000",
    inflation_pct: "6.0",
  });
  const [retireResult, setRetireResult] = useState(null);

  // --- 2. 5-Tier Recommendation Preview State ---
  const [recForm, setRecForm] = useState({
    tier: "combined",
    risk_score: 3,
    custom_equity: "40.00",
    custom_mutual_fund: "30.00",
    custom_debt: "25.00",
    custom_cash: "5.00",
    locked_equity: "50.00",
    locked_mutual_fund: "20.00",
    locked_debt: "25.00",
    locked_cash: "5.00",
  });
  const [recResult, setRecResult] = useState(null);

  // --- 3. Portfolio Holdings, Goals & Plans State ---
  const [holdings, setHoldings] = useState([]);
  const [goals, setGoals] = useState([]);
  const [plans, setPlans] = useState([]);
  const [newHolding, setNewHolding] = useState({
    symbol: "",
    name: "",
    asset_class: "equity",
    units: "10",
    avg_cost: "250.00",
  });

  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState({ type: "", message: "" });

  const buildHeaders = useCallback(() => {
    const headers = {
      Accept: "application/json",
      "Content-Type": "application/json",
    };
    if (authHeader.trim()) {
      headers.Authorization = authHeader.trim();
    }
    return headers;
  }, [authHeader]);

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

  const saveAuthHeader = (val) => {
    setAuthHeader(val);
    localStorage.setItem("pp_auth_header", val);
  };

  async function postJson(path, body) {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: buildHeaders(),
      body: JSON.stringify(body),
    });
    const data = await parseResponseBody(res);
    if (!res.ok) {
      throw new Error(data.detail || `Request failed (HTTP ${res.status})`);
    }
    return data;
  }

  async function handleGoalProjection(e) {
    e.preventDefault();
    setBusy(true);
    setBanner({ type: "", message: "" });
    try {
      const data = await postJson("/api/planning/projections/goal/", {
        ...goalForm,
        years_to_goal: Number(goalForm.years_to_goal),
      });
      setGoalResult(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleRetirementProjection(e) {
    e.preventDefault();
    setBusy(true);
    setBanner({ type: "", message: "" });
    try {
      const data = await postJson("/api/planning/projections/retirement/", {
        ...retireForm,
        current_age: Number(retireForm.current_age),
        retirement_age: Number(retireForm.retirement_age),
        retirement_horizon_years: Number(retireForm.retirement_horizon_years),
      });
      setRetireResult(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleRecommendationPreview(e) {
    e.preventDefault();
    setBusy(true);
    setBanner({ type: "", message: "" });

    const payload = {
      tier: recForm.tier,
      risk_score: Number(recForm.risk_score),
    };

    if (recForm.tier === "customized") {
      payload.custom_weights = {
        equity: recForm.custom_equity,
        mutual_fund: recForm.custom_mutual_fund,
        debt: recForm.custom_debt,
        cash: recForm.custom_cash,
      };
    }

    if (recForm.tier === "locked") {
      payload.locked_weights = {
        equity: recForm.locked_equity,
        mutual_fund: recForm.locked_mutual_fund,
        debt: recForm.locked_debt,
        cash: recForm.locked_cash,
      };
    }

    try {
      const data = await postJson("/api/planning/recommendations/preview/", payload);
      setRecResult(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  const loadPortfolioData = useCallback(async () => {
    setBusy(true);
    setBanner({ type: "", message: "" });
    try {
      const [hRes, gRes, pRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/portfolio/holdings/`, { headers: buildHeaders() }),
        fetch(`${API_BASE_URL}/api/portfolio/goals/`, { headers: buildHeaders() }),
        fetch(`${API_BASE_URL}/api/portfolio/plans/`, { headers: buildHeaders() }),
      ]);

      const [hData, gData, pData] = await Promise.all([
        parseResponseBody(hRes),
        parseResponseBody(gRes),
        parseResponseBody(pRes),
      ]);

      if ([hRes.status, gRes.status, pRes.status].some((s) => s === 401 || s === 403)) {
        throw new Error(
          "Authentication required for /api/portfolio/*. Add an Authorization header above (e.g. 'Token <key>')."
        );
      }

      if (!hRes.ok || !gRes.ok || !pRes.ok) {
        const detail = hData.detail || gData.detail || pData.detail;
        throw new Error(detail || "Could not load portfolio records from Django.");
      }

      setHoldings(extractList(hData));
      setGoals(extractList(gData));
      setPlans(extractList(pData));
    } catch (err) {
      setBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }, [buildHeaders]);

  async function handleAddHolding(e) {
    e.preventDefault();
    setBusy(true);
    setBanner({ type: "", message: "" });
    try {
      await postJson("/api/portfolio/holdings/", newHolding);
      setNewHolding({
        symbol: "",
        name: "",
        asset_class: "equity",
        units: "10",
        avg_cost: "250.00",
      });
      await loadPortfolioData();
      setBanner({ type: "success", message: "Holding saved to portfolio." });
    } catch (err) {
      setBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  const healthDotClass =
    healthStatus === "ok"
      ? "health-dot health-dot--ok"
      : healthStatus === "error"
      ? "health-dot health-dot--error"
      : "health-dot";

  return (
    <div className="app-shell">
      <main className="app-page">
        {/* Top Header */}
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
              {healthStatus === "ok" && `API Online · ${healthPayload?.service || "v1"}`}
              {healthStatus === "error" && "API Offline"}
            </span>
            <button type="button" onClick={checkHealth} className="btn-ghost">
              Refresh
            </button>
          </div>
        </header>

        {/* Auth Bar */}
        <section className="auth-card">
          <label className="auth-label">
            <span>Authorization Token</span>
            <input
              type="text"
              placeholder="Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
              value={authHeader}
              onChange={(e) => saveAuthHeader(e.target.value)}
              className="auth-input"
            />
          </label>
          <span className="auth-hint">
            Required for role-scoped portfolio records under{" "}
            <code className="inline-code">/api/portfolio/*</code>.
          </span>
        </section>

        {/* Navigation Tabs */}
        <nav className="tab-bar" aria-label="Dashboard sections">
          <button
            type="button"
            onClick={() => setActiveTab("projections")}
            className={`tab-btn ${activeTab === "projections" ? "tab-btn--active" : ""}`}
          >
            Goal &amp; Retirement Projections
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("recommendations")}
            className={`tab-btn ${
              activeTab === "recommendations" ? "tab-btn--active" : ""
            }`}
          >
            5-Tier Recommendation Preview
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveTab("portfolio");
              loadPortfolioData();
            }}
            className={`tab-btn ${activeTab === "portfolio" ? "tab-btn--active" : ""}`}
          >
            Portfolio Holdings &amp; Plans
          </button>
        </nav>

        {/* Status Banner */}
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

        {/* TAB 1: Projections */}
        {activeTab === "projections" && (
          <div className="grid-two">
            <form onSubmit={handleGoalProjection} className="card">
              <div className="card-header">
                <h2 className="card-title">Goal Projection</h2>
                <span className="badge">SIP &amp; Corpus</span>
              </div>

              <div className="form-grid">
                <Field
                  label="Current Savings"
                  value={goalForm.current_amount}
                  onChange={(v) => setGoalForm({ ...goalForm, current_amount: v })}
                />
                <Field
                  label="Monthly Contribution"
                  value={goalForm.monthly_contribution}
                  onChange={(v) =>
                    setGoalForm({ ...goalForm, monthly_contribution: v })
                  }
                />
                <Field
                  label="Target Amount"
                  value={goalForm.target_amount}
                  onChange={(v) => setGoalForm({ ...goalForm, target_amount: v })}
                />
                <Field
                  label="Expected Annual Return (%)"
                  value={goalForm.annual_return_pct}
                  onChange={(v) =>
                    setGoalForm({ ...goalForm, annual_return_pct: v })
                  }
                />
                <Field
                  label="Years to Goal"
                  type="number"
                  value={goalForm.years_to_goal}
                  onChange={(v) => setGoalForm({ ...goalForm, years_to_goal: v })}
                />
              </div>

              <button type="submit" disabled={busy} className="btn-primary">
                {busy ? "Calculating..." : "Calculate Goal"}
              </button>

              {goalResult && (
                <div className="metrics-panel">
                  <div className="metrics-top">
                    <span className="metrics-title">Projection Summary</span>
                    <span
                      className={`badge ${
                        goalResult.on_track ? "badge--ok" : "badge--warn"
                      }`}
                    >
                      {goalResult.on_track ? "On Track" : "Needs Adjustment"}
                    </span>
                  </div>
                  <MetricRow
                    label="Projected Corpus"
                    value={goalResult.projected_corpus}
                    highlight
                  />
                  <MetricRow label="Target Amount" value={goalResult.target_amount} />
                  <MetricRow
                    label="Shortfall / Surplus"
                    value={goalResult.shortfall_or_surplus}
                  />
                  <MetricRow
                    label="Required Monthly SIP"
                    value={goalResult.required_monthly_sip}
                  />
                </div>
              )}
            </form>

            <form onSubmit={handleRetirementProjection} className="card">
              <div className="card-header">
                <h2 className="card-title">Retirement Projection</h2>
                <span className="badge">Inflation-Adjusted</span>
              </div>

              <div className="form-grid">
                <Field
                  label="Current Age"
                  type="number"
                  value={retireForm.current_age}
                  onChange={(v) => setRetireForm({ ...retireForm, current_age: v })}
                />
                <Field
                  label="Retirement Age"
                  type="number"
                  value={retireForm.retirement_age}
                  onChange={(v) =>
                    setRetireForm({ ...retireForm, retirement_age: v })
                  }
                />
                <Field
                  label="Retirement Horizon (Yrs)"
                  type="number"
                  value={retireForm.retirement_horizon_years}
                  onChange={(v) =>
                    setRetireForm({ ...retireForm, retirement_horizon_years: v })
                  }
                />
                <Field
                  label="Current Retirement Savings"
                  value={retireForm.current_savings}
                  onChange={(v) =>
                    setRetireForm({ ...retireForm, current_savings: v })
                  }
                />
                <Field
                  label="Monthly Investment"
                  value={retireForm.monthly_investment}
                  onChange={(v) =>
                    setRetireForm({ ...retireForm, monthly_investment: v })
                  }
                />
                <Field
                  label="Expected Annual Return (%)"
                  value={retireForm.annual_return_pct}
                  onChange={(v) =>
                    setRetireForm({ ...retireForm, annual_return_pct: v })
                  }
                />
                <Field
                  label="Monthly Expense Today"
                  value={retireForm.desired_monthly_retirement_expense_today}
                  onChange={(v) =>
                    setRetireForm({
                      ...retireForm,
                      desired_monthly_retirement_expense_today: v,
                    })
                  }
                />
                <Field
                  label="Inflation Rate (%)"
                  value={retireForm.inflation_pct}
                  onChange={(v) => setRetireForm({ ...retireForm, inflation_pct: v })}
                />
              </div>

              <button type="submit" disabled={busy} className="btn-primary">
                {busy ? "Calculating..." : "Calculate Retirement"}
              </button>

              {retireResult && (
                <div className="metrics-panel">
                  <div className="metrics-top">
                    <span className="metrics-title">Retirement Readiness</span>
                    <span className="badge">
                      {retireResult.years_to_retirement} yrs to retire
                    </span>
                  </div>
                  <MetricRow
                    label="Projected Corpus"
                    value={retireResult.projected_corpus_at_retirement}
                    highlight
                  />
                  <MetricRow
                    label="Estimated Corpus Needed"
                    value={retireResult.estimated_corpus_needed}
                  />
                  <MetricRow
                    label="Gap / Surplus"
                    value={retireResult.corpus_gap_or_surplus}
                  />
                  <MetricRow
                    label="Est. Monthly Income"
                    value={retireResult.estimated_monthly_income_in_retirement}
                  />
                </div>
              )}
            </form>
          </div>
        )}

        {/* TAB 2: 5-Tier Recommendation Preview */}
        {activeTab === "recommendations" && (
          <form onSubmit={handleRecommendationPreview} className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">5-Tier Recommendation Preview</h2>
                <p className="card-sub">
                  Preview target weights across equity, mutual funds, debt, and cash.
                </p>
              </div>
              <span className="badge">100.00% Allocation</span>
            </div>

            <div className="form-grid">
              <label className="field-label">
                <span>Recommendation Tier</span>
                <select
                  value={recForm.tier}
                  onChange={(e) => setRecForm({ ...recForm, tier: e.target.value })}
                  className="field-input"
                >
                  {TIERS.map((t) => (
                    <option key={t} value={t}>
                      {TIER_LABELS[t] || t} ({t})
                    </option>
                  ))}
                </select>
              </label>

              <label className="field-label">
                <span>Risk Score (1 Conservative – 5 Aggressive)</span>
                <select
                  value={recForm.risk_score}
                  onChange={(e) =>
                    setRecForm({ ...recForm, risk_score: e.target.value })
                  }
                  className="field-input"
                >
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      Risk Level {n}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {recForm.tier === "customized" && (
              <div className="sub-box">
                <div className="sub-box-title">
                  Custom Target Weights (must sum to 100.00%)
                </div>
                <div className="form-grid">
                  <Field
                    label="Equity %"
                    value={recForm.custom_equity}
                    onChange={(v) => setRecForm({ ...recForm, custom_equity: v })}
                  />
                  <Field
                    label="Mutual Fund %"
                    value={recForm.custom_mutual_fund}
                    onChange={(v) =>
                      setRecForm({ ...recForm, custom_mutual_fund: v })
                    }
                  />
                  <Field
                    label="Debt %"
                    value={recForm.custom_debt}
                    onChange={(v) => setRecForm({ ...recForm, custom_debt: v })}
                  />
                  <Field
                    label="Cash %"
                    value={recForm.custom_cash}
                    onChange={(v) => setRecForm({ ...recForm, custom_cash: v })}
                  />
                </div>
              </div>
            )}

            {recForm.tier === "locked" && (
              <div className="sub-box">
                <div className="sub-box-title">
                  Locked Policy Weights (must sum to 100.00%)
                </div>
                <div className="form-grid">
                  <Field
                    label="Equity %"
                    value={recForm.locked_equity}
                    onChange={(v) => setRecForm({ ...recForm, locked_equity: v })}
                  />
                  <Field
                    label="Mutual Fund %"
                    value={recForm.locked_mutual_fund}
                    onChange={(v) =>
                      setRecForm({ ...recForm, locked_mutual_fund: v })
                    }
                  />
                  <Field
                    label="Debt %"
                    value={recForm.locked_debt}
                    onChange={(v) => setRecForm({ ...recForm, locked_debt: v })}
                  />
                  <Field
                    label="Cash %"
                    value={recForm.locked_cash}
                    onChange={(v) => setRecForm({ ...recForm, locked_cash: v })}
                  />
                </div>
              </div>
            )}

            <button type="submit" disabled={busy} className="btn-primary">
              {busy ? "Previewing..." : "Preview Allocation"}
            </button>

            {recResult && (
              <div className="metrics-panel">
                <div className="metrics-top">
                  <span className="metrics-title">
                    Tier: {TIER_LABELS[recResult.tier] || recResult.tier}
                  </span>
                  <span className="badge">{recResult.tier}</span>
                </div>

                <div className="weight-list">
                  {Object.entries(recResult.weights || {}).map(([asset, pct]) => {
                    const numericPct = Math.max(
                      0,
                      Math.min(100, Number(pct) || 0)
                    );
                    const color = ASSET_COLORS[asset] || "#4f46e5";
                    return (
                      <div key={asset} className="weight-row">
                        <div className="weight-meta">
                          <span className="weight-name">
                            <span
                              className="weight-swatch"
                              style={{ backgroundColor: color }}
                            />
                            {asset.replace("_", " ")}
                          </span>
                          <span className="tabular-num">{pct}%</span>
                        </div>
                        <div className="weight-track">
                          <div
                            className="weight-fill"
                            style={{
                              width: `${numericPct}%`,
                              backgroundColor: color,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </form>
        )}

        {/* TAB 3: Portfolio Holdings, Goals & Plans */}
        {activeTab === "portfolio" && (
          <div className="stack">
            <div className="section-toolbar">
              <div>
                <h2 className="card-title">Portfolio Holdings &amp; Plans</h2>
                <p className="card-sub">
                  Records scoped by your authenticated role in Django.
                </p>
              </div>
              <button
                type="button"
                onClick={loadPortfolioData}
                disabled={busy}
                className="btn-secondary"
              >
                {busy ? "Loading..." : "Reload Records"}
              </button>
            </div>

            <form onSubmit={handleAddHolding} className="card">
              <h3 className="sub-title">Add New Holding</h3>
              <div className="form-grid">
                <Field
                  label="Symbol"
                  placeholder="e.g. NIFTYBEES or FUND1"
                  value={newHolding.symbol}
                  onChange={(v) => setNewHolding({ ...newHolding, symbol: v })}
                />
                <Field
                  label="Asset Name"
                  placeholder="e.g. Nifty 50 Index ETF"
                  value={newHolding.name}
                  onChange={(v) => setNewHolding({ ...newHolding, name: v })}
                />
                <label className="field-label">
                  <span>Asset Class</span>
                  <select
                    value={newHolding.asset_class}
                    onChange={(e) =>
                      setNewHolding({ ...newHolding, asset_class: e.target.value })
                    }
                    className="field-input"
                  >
                    {ASSET_CLASSES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </label>
                <Field
                  label="Units"
                  value={newHolding.units}
                  onChange={(v) => setNewHolding({ ...newHolding, units: v })}
                />
                <Field
                  label="Average Cost"
                  value={newHolding.avg_cost}
                  onChange={(v) => setNewHolding({ ...newHolding, avg_cost: v })}
                />
              </div>
              <button type="submit" disabled={busy} className="btn-primary">
                {busy ? "Saving..." : "Save Holding"}
              </button>
            </form>

            <section className="card">
              <div className="card-header">
                <h3 className="sub-title">Holdings</h3>
                <span className="badge">{holdings.length} items</span>
              </div>

              {holdings.length === 0 ? (
                <p className="muted-text">
                  No holdings loaded yet. Add an auth token above and click Reload
                  Records.
                </p>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Symbol</th>
                        <th>Name</th>
                        <th>Class</th>
                        <th className="num-col">Units</th>
                        <th className="num-col">Avg Cost</th>
                        <th className="num-col">Cost Basis</th>
                      </tr>
                    </thead>
                    <tbody>
                      {holdings.map((h) => (
                        <tr key={h.id}>
                          <td>
                            <span className="symbol-chip">{h.symbol}</span>
                          </td>
                          <td>{h.name}</td>
                          <td>{h.asset_class}</td>
                          <td className="num-col">{h.units}</td>
                          <td className="num-col">{h.avg_cost}</td>
                          <td className="num-col">
                            <strong>{h.cost_basis}</strong>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <div className="grid-two">
              <section className="card">
                <div className="card-header">
                  <h3 className="sub-title">Goals</h3>
                  <span className="badge">{goals.length}</span>
                </div>
                {goals.length === 0 ? (
                  <p className="muted-text">No goals loaded yet.</p>
                ) : (
                  <ul className="clean-list">
                    {goals.map((g) => (
                      <li key={g.id} className="list-item">
                        <div>
                          <div className="item-title">{g.title}</div>
                          <div className="item-sub">
                            Current {g.current_amount} · Target {g.target_amount}
                          </div>
                        </div>
                        <span className="badge">{g.target_year}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="card">
                <div className="card-header">
                  <h3 className="sub-title">Recommendation Plans</h3>
                  <span className="badge">{plans.length}</span>
                </div>
                {plans.length === 0 ? (
                  <p className="muted-text">No recommendation plans loaded yet.</p>
                ) : (
                  <ul className="clean-list">
                    {plans.map((p) => (
                      <li key={p.id} className="list-item">
                        <div>
                          <div className="item-title">
                            {TIER_LABELS[p.tier] || p.tier}
                          </div>
                          <div className="item-sub">
                            Eq {p.equity_weight}% · MF {p.mutual_fund_weight}% · Debt{" "}
                            {p.debt_weight}% · Cash {p.cash_weight}%
                          </div>
                        </div>
                        <span
                          className={`badge ${
                            p.is_locked ? "badge--locked" : "badge--active"
                          }`}
                        >
                          {p.is_locked ? "Locked" : "Active"}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function Field({ label, value, onChange, type = "text", placeholder = "" }) {
  return (
    <label className="field-label">
      <span>{label}</span>
      <input
        type={type}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="field-input"
      />
    </label>
  );
}

function MetricRow({ label, value, highlight = false }) {
  return (
    <div className="metric-row">
      <span className="metric-label">{label}</span>
      <span
        className={`tabular-num ${highlight ? "metric-value--highlight" : ""}`}
      >
        {value}
      </span>
    </div>
  );
}