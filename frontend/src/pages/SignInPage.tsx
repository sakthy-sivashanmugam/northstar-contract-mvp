import { useState } from "react";
import type { FormEvent } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";

import { ApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { safeNextPath } from "../auth/RequireAuth";
import { TopBar } from "../components/TopBar";

export function SignInPage() {
  const { user, signIn, lastSignOutReason } = useAuth();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const next = safeNextPath(params.get("next"));

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) return <Navigate to={next} replace />;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await signIn(email.trim(), password);
      navigate(next, { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 401
          ? "Email or password is incorrect."
          : err instanceof ApiError && err.status === 422
            ? "Enter your email and password."
            : err instanceof ApiError
              ? err.message
              : "Sign-in failed. Try again.",
      );
      setSubmitting(false);
    }
  }

  return (
    <div className="app">
      <TopBar />
      <main className="signin">
        <form className="signin__form" onSubmit={onSubmit} noValidate>
          <h1>Sign in</h1>
          <p className="muted">Use your Northstar Contracts account to view supplier contracts.</p>

          {lastSignOutReason === "expired" && !error && (
            <p className="notice" role="status">
              Your session has expired. Sign in again to continue.
            </p>
          )}
          {error && (
            <p className="notice notice--error" role="alert">
              {error}
            </p>
          )}

          <div className="field">
            <label htmlFor="signin-email">Email</label>
            <input
              id="signin-email"
              type="email"
              autoComplete="username"
              required
              maxLength={320}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="signin-password">Password</label>
            <input
              id="signin-password"
              type="password"
              autoComplete="current-password"
              required
              maxLength={72}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn--primary" disabled={submitting || !email || !password}>
            {submitting ? "Signing in…" : "Sign in"}
          </button>
          <p className="signin__note">
            Local development accounts only. All contracts and people shown are fictional sample data.
          </p>
        </form>
      </main>
    </div>
  );
}
