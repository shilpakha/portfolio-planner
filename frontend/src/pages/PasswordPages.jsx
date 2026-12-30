import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { API_BASE_URL, buildHeaders, parseResponseBody } from "../api/client";
import Field from "../components/Field";

const OFFLINE = "Couldn't reach the server. Check your connection and try again.";
const BROKEN = "Something went wrong on our side. Please try again.";

async function send(path, body) {
  const res = await fetch(`${API_BASE_URL}/api/auth/password/${path}/`, {
    method: "POST",
    headers: buildHeaders(),
    body: JSON.stringify(body),
  });
  return { res, data: await parseResponseBody(res) };
}

function message(res, data) {
  return [400, 429, 503].includes(res.status) && data.detail
    ? [].concat(data.detail).join(" ")
    : BROKEN;
}

function FormError({ text }) {
  return (
    text && (
      <div role="alert" className="banner banner--error">
        {text}
      </div>
    )
  );
}

export function ForgotPasswordPage({ onBanner }) {
  const [email, setEmail] = useState("");
  const [errors, setErrors] = useState({});
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setSending(true);
    setErrors({});
    onBanner({ type: "", message: "" });
    try {
      const { res, data } = await send("forgot", { email: email.trim() });
      if (res.ok) setSent(data.detail);
      else if (res.status === 400 && data.email) setErrors({ email: data.email });
      else setErrors({ form: message(res, data) });
    } catch {
      setErrors({ form: OFFLINE });
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="card account-card">
      <h2 className="card-title">{sent ? "Check your email" : "Forgot your password?"}</h2>
      {sent ? (
        <div role="status">
          <p className="card-sub account-intro">
            {sent} It works for one hour. If you don&apos;t see it, check your spam folder.
          </p>
        </div>
      ) : (
        <>
          <p className="card-sub account-intro">
            Enter the email you registered with, and we&apos;ll send you a link to choose a new
            password.
          </p>
          <form onSubmit={handleSubmit}>
            <FormError text={errors.form} />
            <Field
              name="email"
              label="Email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              problems={errors.email}
            />
            <button type="submit" disabled={sending} className="btn-primary account-submit">
              {sending ? "Sending..." : "Send link"}
            </button>
          </form>
        </>
      )}
      <p className="account-switch">
        <Link to="/login">Back to sign in</Link>
      </p>
    </section>
  );
}

export function ResetPasswordPage({ onReset, onBanner }) {
  const navigate = useNavigate();
  const [uid, token] = useLocation().hash.slice(1).split("/");
  const [form, setForm] = useState({ password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [showPassword, setShowPassword] = useState(false);
  const [sending, setSending] = useState(false);
  const type = showPassword ? "text" : "password";

  function change(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    setErrors({});
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (form.password !== form.confirm) {
      setErrors({ confirm: ["The passwords don't match."] });
      return;
    }
    setSending(true);
    setErrors({});
    onBanner({ type: "", message: "" });
    try {
      const { res, data } = await send("reset", { uid, token, password: form.password });
      if (res.ok) {
        onReset(data.username);
        navigate("/login", { replace: true });
        return;
      }
      if (res.status === 400 && data.password) setErrors({ password: data.password });
      else setErrors({ form: message(res, data) });
    } catch {
      setErrors({ form: OFFLINE });
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="card account-card">
      <h2 className="card-title">Choose a new password</h2>
      {uid && token ? (
        <>
          <p className="card-sub account-intro">You&apos;ll be signed out on all your devices.</p>
          <form onSubmit={handleSubmit}>
            <FormError text={errors.form} />
            <Field
              name="password"
              label="New password"
              type={type}
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              value={form.password}
              onChange={change}
              problems={errors.password}
              hint="At least 8 characters, and not a common password."
            />
            <Field
              name="confirm"
              label="New password again"
              type={type}
              autoComplete="new-password"
              value={form.confirm}
              onChange={change}
              problems={errors.confirm}
            />
            <label className="account-show">
              <input
                type="checkbox"
                checked={showPassword}
                onChange={(e) => setShowPassword(e.target.checked)}
              />
              Show password
            </label>
            <button type="submit" disabled={sending} className="btn-primary account-submit">
              {sending ? "Saving..." : "Save new password"}
            </button>
          </form>
        </>
      ) : (
        <p className="card-sub account-intro">
          This link is incomplete. Open it from your email again, or ask for a new one.
        </p>
      )}
      <p className="account-switch">
        <Link to="/forgot-password">Send me a new link</Link>
      </p>
    </section>
  );
}
