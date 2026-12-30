import { useState } from "react";
import { postJson } from "../api/client";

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

const ASSET_COLORS = {
  equity: "var(--primary)",
  mutual_fund: "#0ea5e9",
  debt: "#10b981",
  cash: "#f59e0b",
};

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label className="field-label">
      <span>{label}</span>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="field-input"
      />
    </label>
  );
}

export default function RecommendationsPage({
  authHeader,
  busy,
  setBusy,
  onBanner,
}) {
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

  async function handleRecommendationPreview(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });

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
      const data = await postJson(
        "/api/planning/recommendations/preview/",
        payload,
        authHeader
      );
      setRecResult(data);
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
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
              onChange={(v) => setRecForm({ ...recForm, locked_mutual_fund: v })}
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
              const numericPct = Math.max(0, Math.min(100, Number(pct) || 0));
              const color = ASSET_COLORS[asset] || "var(--primary)";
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
  );
}