import { useState } from "react";

const VERBS = {
  delete: ["Delete", "Deleting..."],
  lock: ["Lock plan", "Locking..."],
  unlock: ["Unlock plan", "Unlocking..."],
};

export function RecordActions({ name, open, onOpen, locked, canLock, hasTransactions }) {
  const button = (mode, label) => (
    <button
      type="button"
      className="btn-ghost"
      aria-label={`${label} ${name}`}
      aria-expanded={open === mode}
      onClick={() => onOpen(open === mode ? null : mode)}
    >
      {label}
    </button>
  );

  // The server applies the same rules.
  if (locked && !canLock) return null;
  return (
    <div className="record-actions">
      {!locked && button("edit", "Edit")}
      {hasTransactions && button("transactions", "Transactions")}
      {canLock && (locked ? button("unlock", "Unlock") : button("lock", "Lock"))}
      {button("delete", "Delete")}
    </div>
  );
}

export function RecordPanel({ mode, name, warning, fields, record, onSubmit, onClose }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(fields.map((f) => [f.name, String(record[f.name] ?? "")]))
  );
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const editing = mode === "edit";

  async function handleSubmit(e) {
    e.preventDefault();
    setSending(true);
    setError("");
    try {
      await onSubmit(form);
    } catch (err) {
      setError(err.message);
      setSending(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className={`record-panel ${mode === "delete" ? "record-panel--danger" : ""}`}
      aria-label={`${editing ? "Edit" : VERBS[mode][0]} ${name}`}
    >
      {editing ? (
        <div className="form-grid">
          {fields.map((f) => (
            <label key={f.name} className="field-label">
              <span>{f.label}</span>
              {f.options ? (
                <select
                  className="field-input"
                  value={form[f.name]}
                  onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
                >
                  {f.options.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  className="field-input"
                  inputMode={f.number ? "decimal" : undefined}
                  required={!f.optional}
                  value={form[f.name]}
                  onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
                  placeholder={f.placeholder}
                />
              )}
            </label>
          ))}
        </div>
      ) : (
        <p className="record-warning">{warning}</p>
      )}
      {error && (
        <p role="alert" className="field-error">
          {error}
        </p>
      )}
      <div className="record-actions">
        <button
          type="submit"
          disabled={sending}
          className={mode === "delete" ? "btn-danger" : "btn-primary"}
        >
          {editing
            ? sending
              ? "Saving..."
              : "Save changes"
            : VERBS[mode][sending ? 1 : 0]}
        </button>
        <button type="button" className="btn-secondary" onClick={onClose}>
          Cancel
        </button>
      </div>
    </form>
  );
}
