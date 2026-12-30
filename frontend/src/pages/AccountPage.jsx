import { useState } from "react";
import { Link } from "react-router-dom";
import { API_BASE_URL, buildHeaders, parseResponseBody } from "../api/client";

const EMPTY = { username: "", email: "", password: "", confirm: "" };

export default function AccountPage({ mode, onSignedIn, onBanner }) {
  const registering = mode === "register";
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [showPassword, setShowPassword] = useState(false);
  const [sending, setSending] = useState(false);

  function change(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    setErrors((prev) => ({ ...prev, [name]: undefined, form: undefined }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (registering && form.password !== form.confirm) {
      setErrors({ confirm: ["The passwords don't match."] });
      return;
    }
    setSending(true);
    setErrors({});
    onBanner({ type: "", message: "" });
    try {
      const username = form.username.trim();
      const body = { username, password: form.password };
      if (registering) body.email = form.email.trim();
      const res = await fetch(
        `${API_BASE_URL}/api/auth/${registering ? "register" : "token"}/`,
        { method: "POST", headers: buildHeaders(), body: JSON.stringify(body) }
      );
      const data = await parseResponseBody(res);
      if (res.ok && data.token) {
        onSignedIn(data.token, username, registering);
        return;
      }
      if (res.status === 400 && (data.username || data.email || data.password)) {
        setErrors(data);
      } else if (res.status === 400 && data.non_field_errors) {
        setErrors({ form: ["Wrong username or password."] });
      } else if (res.status === 429) {
        setErrors({ form: [data.detail] });
      } else {
        setErrors({ form: ["Something went wrong on our side. Please try again."] });
      }
    } catch {
      setErrors({ form: ["Couldn't reach the server. Check your connection and try again."] });
    } finally {
      setSending(false);
    }
  }

  function field(name, label, props, hint) {
    const problems = errors[name];
    const noteId = problems || hint ? `${name}-note` : undefined;
    return (
      <div className="field-label">
        <label htmlFor={name}>{label}</label>
        <input
          id={name}
          name={name}
          value={form[name]}
          onChange={change}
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

  const passwordType = showPassword ? "text" : "password";

  return (
    <section className="card account-card">
      <h2 className="card-title">{registering ? "Create your account" : "Sign in"}</h2>
      <p className="card-sub account-intro">
        {registering
          ? "Save your holdings, goals and plans in one place."
          : "Welcome back. Sign in to see your portfolio."}
      </p>

      <form onSubmit={handleSubmit}>
        {errors.form && (
          <div role="alert" className="banner banner--error">
            {errors.form.join(" ")}
          </div>
        )}
        {field(
          "username",
          "Username",
          {
            type: "text",
            autoComplete: "username",
            autoCapitalize: "none",
            spellCheck: false,
            ...(registering && { minLength: 3, maxLength: 30 }),
          },
          registering && "3 to 30 letters or numbers, no spaces."
        )}
        {registering && field("email", "Email", { type: "email", autoComplete: "email" })}
        {field(
          "password",
          "Password",
          {
            type: passwordType,
            autoComplete: registering ? "new-password" : "current-password",
            ...(registering && { minLength: 8, maxLength: 128 }),
          },
          registering && "At least 8 characters, and not a common password."
        )}
        {registering &&
          field("confirm", "Password again", {
            type: passwordType,
            autoComplete: "new-password",
          })}
        <label className="account-show">
          <input
            type="checkbox"
            checked={showPassword}
            onChange={(e) => setShowPassword(e.target.checked)}
          />
          Show password
        </label>
        <button type="submit" disabled={sending} className="btn-primary account-submit">
          {registering
            ? sending
              ? "Creating account..."
              : "Create account"
            : sending
            ? "Signing in..."
            : "Sign in"}
        </button>
      </form>

      <p className="account-switch">
        {registering ? "Already have an account? " : "New here? "}
        <Link to={registering ? "/login" : "/register"}>
          {registering ? "Sign in" : "Create an account"}
        </Link>
      </p>
    </section>
  );
}
