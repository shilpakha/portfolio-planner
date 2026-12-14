import { useState } from "react";
import { postJson } from "../api/client";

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

export default function ProjectionsPage({ authHeader, busy, setBusy, onBanner }) {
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

  async function handleGoalProjection(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      const data = await postJson(
        "/api/planning/projections/goal/",
        {
          ...goalForm,
          years_to_goal: Number(goalForm.years_to_goal),
        },
        authHeader
      );
      setGoalResult(data);
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleRetirementProjection(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      const data = await postJson(
        "/api/planning/projections/retirement/",
        {
          ...retireForm,
          current_age: Number(retireForm.current_age),
          retirement_age: Number(retireForm.retirement_age),
          retirement_horizon_years: Number(retireForm.retirement_horizon_years),
        },
        authHeader
      );
      setRetireResult(data);
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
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
            onChange={(v) => setGoalForm({ ...goalForm, monthly_contribution: v })}
          />
          <Field
            label="Target Amount"
            value={goalForm.target_amount}
            onChange={(v) => setGoalForm({ ...goalForm, target_amount: v })}
          />
          <Field
            label="Expected Annual Return (%)"
            value={goalForm.annual_return_pct}
            onChange={(v) => setGoalForm({ ...goalForm, annual_return_pct: v })}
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
            onChange={(v) => setRetireForm({ ...retireForm, retirement_age: v })}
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
  );
}