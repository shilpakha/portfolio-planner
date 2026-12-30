export default function Field({ name, label, value, onChange, problems, hint, ...props }) {
  const noteId = problems || hint ? `${name}-note` : undefined;
  return (
    <div className="field-label">
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        value={value}
        onChange={onChange}
        className="field-input"
        aria-invalid={Boolean(problems)}
        aria-describedby={noteId}
        required
        {...props}
      />
      {problems ? (
        <span id={noteId} role="alert" className="field-error">
          {[].concat(problems).join(" ")}
        </span>
      ) : (
        hint && (
          <span id={noteId} className="field-hint">
            {hint}
          </span>
        )
      )}
    </div>
  );
}
