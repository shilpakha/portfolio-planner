import { Fragment, useCallback, useEffect, useState } from "react";
import { RecordActions, RecordPanel } from "../components/Record";
import {
  API_BASE_URL,
  buildHeaders,
  extractList,
  parseResponseBody,
  postJson,
  reportSignedOut,
  requestJson,
} from "../api/client";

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

// What can be edited in each kind of record.
const FIELDS = {
  holdings: [
    { name: "symbol", label: "Symbol" },
    { name: "name", label: "Asset Name" },
    { name: "asset_class", label: "Asset Class", options: ASSET_CLASSES.map((c) => [c, c]) },
    { name: "units", label: "Units", number: true },
    { name: "avg_cost", label: "Average Cost", number: true },
  ],
  goals: [
    { name: "title", label: "Goal Title" },
    { name: "current_amount", label: "Current Savings", number: true },
    { name: "target_amount", label: "Target Amount", number: true },
    { name: "monthly_contribution", label: "Monthly Contribution", number: true },
    { name: "expected_annual_return", label: "Expected Annual Return (%)", number: true },
    { name: "target_year", label: "Target Year", number: true },
  ],
  plans: [
    { name: "tier", label: "Tier", options: TIERS.map((t) => [t, TIER_LABELS[t]]) },
    { name: "equity_weight", label: "Equity Weight (%)", number: true },
    { name: "mutual_fund_weight", label: "Mutual Fund Weight (%)", number: true },
    { name: "debt_weight", label: "Debt Weight (%)", number: true },
    { name: "cash_weight", label: "Cash Weight (%)", number: true },
    { name: "notes", label: "Notes", optional: true },
  ],
};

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

export default function PortfolioPage({
  authHeader,
  busy,
  setBusy,
  onBanner,
  holdings,
  setHoldings,
  goals,
  setGoals,
  plans,
  setPlans,
  role,
}) {
  const showClient = Boolean(role) && role !== "client";
  const canLock = role === "manager" || role === "admin";
  // The one record being edited, deleted or locked, such as { key: "goals-3", mode: "edit" }.
  const [open, setOpen] = useState(null);

  const [newHolding, setNewHolding] = useState({
    symbol: "",
    name: "",
    asset_class: "equity",
    units: "10",
    avg_cost: "250.00",
  });

  const [newGoal, setNewGoal] = useState({
    title: "",
    target_amount: "1500000.00",
    current_amount: "250000.00",
    monthly_contribution: "15000.00",
    expected_annual_return: "11.00",
    target_year: "2031",
  });

  const [newPlan, setNewPlan] = useState({
    tier: "combined",
    equity_weight: "40.00",
    mutual_fund_weight: "30.00",
    debt_weight: "25.00",
    cash_weight: "5.00",
    is_locked: false,
    notes: "",
  });

  const loadPortfolioData = useCallback(async () => {
    setBusy(true);
    try {
      const headers = buildHeaders(authHeader);
      const [hRes, gRes, pRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/portfolio/holdings/`, { headers }),
        fetch(`${API_BASE_URL}/api/portfolio/goals/`, { headers }),
        fetch(`${API_BASE_URL}/api/portfolio/plans/`, { headers }),
      ]);

      const [hData, gData, pData] = await Promise.all([
        parseResponseBody(hRes),
        parseResponseBody(gRes),
        parseResponseBody(pRes),
      ]);

      if ([hRes, gRes, pRes].some((res) => res.status === 401)) {
        reportSignedOut(authHeader);
        return;
      }

      if (!hRes.ok || !gRes.ok || !pRes.ok) {
        const detail = hData.detail || gData.detail || pData.detail;
        throw new Error(detail || "Could not load portfolio records from Django.");
      }

      setHoldings(extractList(hData));
      setGoals(extractList(gData));
      setPlans(extractList(pData));
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }, [authHeader, onBanner, setBusy, setGoals, setHoldings, setPlans]);

  useEffect(() => {
    loadPortfolioData();
  }, [loadPortfolioData]);

  async function handleAddHolding(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      await postJson("/api/portfolio/holdings/", newHolding, authHeader);
      setNewHolding({
        symbol: "",
        name: "",
        asset_class: "equity",
        units: "10",
        avg_cost: "250.00",
      });
      await loadPortfolioData();
      onBanner({ type: "success", message: "Holding saved to portfolio." });
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleAddGoal(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      await postJson(
        "/api/portfolio/goals/",
        { ...newGoal, target_year: Number(newGoal.target_year) },
        authHeader
      );
      setNewGoal({
        title: "",
        target_amount: "1500000.00",
        current_amount: "250000.00",
        monthly_contribution: "15000.00",
        expected_annual_return: "11.00",
        target_year: "2031",
      });
      await loadPortfolioData();
      onBanner({ type: "success", message: "Goal saved to portfolio." });
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleAddPlan(e) {
    e.preventDefault();
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      await postJson(
        "/api/portfolio/plans/",
        { ...newPlan, is_locked: Boolean(newPlan.is_locked) },
        authHeader
      );
      setNewPlan({
        tier: "combined",
        equity_weight: "40.00",
        mutual_fund_weight: "30.00",
        debt_weight: "25.00",
        cash_weight: "5.00",
        is_locked: false,
        notes: "",
      });
      await loadPortfolioData();
      onBanner({ type: "success", message: "Recommendation plan saved." });
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    } finally {
      setBusy(false);
    }
  }

  // The buttons and the panel they open, for one record.
  function controls(kind, record, name) {
    const key = `${kind}-${record.id}`;
    const mode = open?.key === key ? open.mode : null;
    const what = showClient ? `${name} for ${record.client_username}` : name;
    const warnings = {
      delete: `Permanently delete ${what}? This can't be undone.`,
      lock: `Lock ${what}? Only managers and admins will be able to unlock or delete it.`,
      unlock: `Unlock ${what}? It can then be edited or deleted.`,
    };

    async function submit(form) {
      const path = `/api/portfolio/${kind}/${record.id}/`;
      if (mode === "delete") await requestJson("DELETE", path, authHeader);
      else if (mode === "edit") await requestJson("PATCH", path, authHeader, form);
      else await requestJson("PATCH", path, authHeader, { is_locked: mode === "lock" });
      setOpen(null);
      const done = { edit: "Saved", delete: "Deleted", lock: "Locked", unlock: "Unlocked" }[mode];
      onBanner({ type: "success", message: `${done} ${name}.` });
      await loadPortfolioData();
    }

    return {
      actions: (
        <RecordActions
          name={name}
          open={mode}
          onOpen={(next) => setOpen(next && { key, mode: next })}
          locked={record.is_locked}
          canLock={kind === "plans" && canLock}
        />
      ),
      panel: mode && (
        <RecordPanel
          key={mode}
          mode={mode}
          name={name}
          warning={warnings[mode]}
          fields={FIELDS[kind]}
          record={record}
          onSubmit={submit}
          onClose={() => setOpen(null)}
        />
      ),
    };
  }

  return (
    <div className="stack">
      <div className="section-toolbar">
        <div>
          <h2 className="card-title">Portfolio Holdings &amp; Plans</h2>
          <p className="card-sub">
            {showClient ? "Records you can see, with each client's name." : "Your holdings, goals and plans."}
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            onBanner({ type: "", message: "" });
            loadPortfolioData();
          }}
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

      <form onSubmit={handleAddGoal} className="card">
        <h3 className="sub-title">Add Financial Goal</h3>
        <div className="form-grid">
          <Field
            label="Goal Title"
            placeholder="e.g. Home Downpayment"
            value={newGoal.title}
            onChange={(v) => setNewGoal({ ...newGoal, title: v })}
          />
          <Field
            label="Current Savings"
            value={newGoal.current_amount}
            onChange={(v) => setNewGoal({ ...newGoal, current_amount: v })}
          />
          <Field
            label="Target Amount"
            value={newGoal.target_amount}
            onChange={(v) => setNewGoal({ ...newGoal, target_amount: v })}
          />
          <Field
            label="Monthly Contribution"
            value={newGoal.monthly_contribution}
            onChange={(v) => setNewGoal({ ...newGoal, monthly_contribution: v })}
          />
          <Field
            label="Expected Annual Return (%)"
            value={newGoal.expected_annual_return}
            onChange={(v) =>
              setNewGoal({ ...newGoal, expected_annual_return: v })
            }
          />
          <Field
            label="Target Year"
            type="number"
            value={newGoal.target_year}
            onChange={(v) => setNewGoal({ ...newGoal, target_year: v })}
          />
        </div>
        <button type="submit" disabled={busy} className="btn-primary">
          {busy ? "Saving..." : "Save Goal"}
        </button>
      </form>

      <form onSubmit={handleAddPlan} className="card">
        <h3 className="sub-title">Add Recommendation Plan</h3>
        <div className="form-grid">
          <label className="field-label">
            <span>Tier</span>
            <select
              value={newPlan.tier}
              onChange={(e) => setNewPlan({ ...newPlan, tier: e.target.value })}
              className="field-input"
            >
              {TIERS.map((t) => (
                <option key={t} value={t}>
                  {TIER_LABELS[t] || t} ({t})
                </option>
              ))}
            </select>
          </label>
          <Field
            label="Equity Weight (%)"
            value={newPlan.equity_weight}
            onChange={(v) => setNewPlan({ ...newPlan, equity_weight: v })}
          />
          <Field
            label="Mutual Fund Weight (%)"
            value={newPlan.mutual_fund_weight}
            onChange={(v) => setNewPlan({ ...newPlan, mutual_fund_weight: v })}
          />
          <Field
            label="Debt Weight (%)"
            value={newPlan.debt_weight}
            onChange={(v) => setNewPlan({ ...newPlan, debt_weight: v })}
          />
          <Field
            label="Cash Weight (%)"
            value={newPlan.cash_weight}
            onChange={(v) => setNewPlan({ ...newPlan, cash_weight: v })}
          />
          <Field
            label="Notes"
            placeholder="Optional plan notes"
            value={newPlan.notes}
            onChange={(v) => setNewPlan({ ...newPlan, notes: v })}
          />
        </div>
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={newPlan.is_locked}
            onChange={(e) =>
              setNewPlan({ ...newPlan, is_locked: e.target.checked })
            }
          />
          <span>Lock plan weights</span>
        </label>
        <button type="submit" disabled={busy} className="btn-primary">
          {busy ? "Saving..." : "Save Plan"}
        </button>
      </form>

      <section className="card">
        <div className="card-header">
          <h3 className="sub-title">Holdings</h3>
          <span className="badge">{holdings.length} items</span>
        </div>

        {holdings.length === 0 ? (
          <p className="muted-text">
            No holdings yet. Add your first one above.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  {showClient && <th>Client</th>}
                  <th>Symbol</th>
                  <th>Name</th>
                  <th>Class</th>
                  <th className="num-col">Units</th>
                  <th className="num-col">Avg Cost</th>
                  <th className="num-col">Cost Basis</th>
                  <th>
                    <span className="visually-hidden">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {holdings.map((h) => {
                  const { actions, panel } = controls("holdings", h, h.symbol);
                  return (
                    <Fragment key={h.id}>
                      <tr>
                        {showClient && <td>{h.client_username}</td>}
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
                        <td>{actions}</td>
                      </tr>
                      {panel && (
                        <tr>
                          <td colSpan={showClient ? 8 : 7}>{panel}</td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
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
            <p className="muted-text">No goals yet.</p>
          ) : (
            <ul className="clean-list">
              {goals.map((g) => {
                const { actions, panel } = controls("goals", g, g.title);
                return (
                  <li key={g.id} className="list-item list-item--record">
                    <div className="record-row">
                      <div>
                        <div className="item-title">{g.title}</div>
                        <div className="item-sub">
                          {showClient && `${g.client_username} · `}
                          Current {g.current_amount} · Target {g.target_amount}
                        </div>
                      </div>
                      <span className="badge">{g.target_year}</span>
                    </div>
                    {actions}
                    {panel}
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="card">
          <div className="card-header">
            <h3 className="sub-title">Recommendation Plans</h3>
            <span className="badge">{plans.length}</span>
          </div>
          {plans.length === 0 ? (
            <p className="muted-text">No recommendation plans yet.</p>
          ) : (
            <ul className="clean-list">
              {plans.map((p) => {
                const { actions, panel } = controls("plans", p, `the ${TIER_LABELS[p.tier] || p.tier} plan`);
                return (
                  <li key={p.id} className="list-item list-item--record">
                    <div className="record-row">
                      <div>
                        <div className="item-title">
                          {TIER_LABELS[p.tier] || p.tier}
                        </div>
                        <div className="item-sub">
                          {showClient && `${p.client_username} · `}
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
                    </div>
                    {actions}
                    {panel}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
