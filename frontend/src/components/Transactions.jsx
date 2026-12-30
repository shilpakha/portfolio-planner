import { useState } from "react";
import { formatDate, formatPrice, formatUnits, today } from "./format";

const EMPTY = { kind: "buy", date: "", units: "", price: "" };

function Input({ label, ...props }) {
  return (
    <label className="field-label">
      <span>{label}</span>
      <input className="field-input" required {...props} />
    </label>
  );
}

// The dated purchases and sales behind one holding, which XIRR is worked out from.
export default function Transactions({ holding, onStart, onAdd, onRemove, onClose }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [removing, setRemoving] = useState(null);

  const dated = holding.transactions.length > 0;
  const undated = !dated && Number(holding.units) > 0;
  const set = (name) => (e) => setForm({ ...form, [name]: e.target.value });

  async function run(action) {
    setSending(true);
    setError("");
    try {
      await action();
      setForm(EMPTY);
      setRemoving(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="record-panel" role="group" aria-label={`Transactions for ${holding.symbol}`}>
      {dated && (
        <ul className="deal-list">
          {holding.transactions.map((t) => {
            const words = `${t.kind === "buy" ? "Bought" : "Sold"} ${formatUnits(t.units)} at ₹${formatPrice(t.price)} on ${formatDate(t.date)}`;
            return (
              <li key={t.id}>
                <span>{words}</span>
                {removing === t.id ? (
                  <span className="record-actions">
                    <button
                      type="button"
                      className="btn-danger"
                      disabled={sending}
                      onClick={() => run(() => onRemove(t.id))}
                    >
                      Delete it
                    </button>
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => setRemoving(null)}
                    >
                      Keep
                    </button>
                  </span>
                ) : (
                  <button
                    type="button"
                    className="btn-ghost"
                    aria-label={`Delete: ${words}`}
                    onClick={() => setRemoving(t.id)}
                  >
                    Delete
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(() => (undated ? onStart(form.date) : onAdd(form)));
        }}
      >
        <p className="record-warning">
          {undated
            ? `When did you buy these ${formatUnits(holding.units)} units at ₹${formatPrice(holding.avg_cost)}? XIRR needs a date. If you bought them on several dates, first edit the units and average cost to match the first purchase, then add the rest here.`
            : "Add a purchase or sale"}
        </p>
        <div className="form-grid">
          {!undated && (
            <label className="field-label">
              <span>Type</span>
              <select className="field-input" value={form.kind} onChange={set("kind")}>
                <option value="buy">Buy</option>
                <option value="sell">Sell</option>
              </select>
            </label>
          )}
          <Input label="Date" type="date" max={today()} value={form.date} onChange={set("date")} />
          {!undated && (
            <>
              <Input label="Units" inputMode="decimal" value={form.units} onChange={set("units")} />
              <Input
                label="Price per unit"
                inputMode="decimal"
                value={form.price}
                onChange={set("price")}
              />
            </>
          )}
        </div>
        {error && (
          <p role="alert" className="field-error">
            {error}
          </p>
        )}
        <div className="record-actions">
          <button type="submit" className="btn-primary" disabled={sending}>
            {sending ? "Saving..." : undated ? "Save date" : "Add"}
          </button>
          <button type="button" className="btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </form>
    </div>
  );
}
