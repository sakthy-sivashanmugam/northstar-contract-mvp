import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";

import { login } from "../api/auth";
import { onUnauthorized, setAccessToken } from "../api/client";
import type { AuthenticatedUser } from "../api/types";

export type SignOutReason = "signed-out" | "expired";

interface AuthState {
  user: AuthenticatedUser | null;
  lastSignOutReason: SignOutReason | null;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: (reason?: SignOutReason) => void;
}

const AuthContext = createContext<AuthState | null>(null);

/** Holds the session in React state only; nothing is persisted in the browser. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [lastSignOutReason, setLastSignOutReason] = useState<SignOutReason | null>(null);
  const expiryTimer = useRef<number | undefined>(undefined);
  const signedIn = useRef(false);

  const signOut = useCallback((reason: SignOutReason = "signed-out") => {
    window.clearTimeout(expiryTimer.current);
    setAccessToken(null);
    // A late 401 from a request started before sign-out must not relabel it as "expired".
    if (!signedIn.current) return;
    signedIn.current = false;
    setUser(null);
    setLastSignOutReason(reason);
  }, []);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const token = await login(email, password);
      setAccessToken(token.access_token);
      signedIn.current = true;
      setUser(token.user);
      setLastSignOutReason(null);
      window.clearTimeout(expiryTimer.current);
      expiryTimer.current = window.setTimeout(() => signOut("expired"), token.expires_in * 1000);
    },
    [signOut],
  );

  useEffect(() => {
    onUnauthorized(() => signOut("expired"));
    return () => {
      onUnauthorized(null);
      window.clearTimeout(expiryTimer.current);
    };
  }, [signOut]);

  const value = useMemo(
    () => ({ user, lastSignOutReason, signIn, signOut }),
    [user, lastSignOutReason, signIn, signOut],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
