import { Navigate, Route, Routes } from "react-router-dom";

import { RequireAuth } from "./auth/RequireAuth";
import { SignInPage } from "./pages/SignInPage";
import { WorkspacePage } from "./pages/WorkspacePage";

export function App() {
  const workspace = (
    <RequireAuth>
      <WorkspacePage />
    </RequireAuth>
  );
  return (
    <Routes>
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/contracts" element={workspace} />
      <Route path="/contracts/:contractId" element={workspace} />
      <Route path="*" element={<Navigate to="/contracts" replace />} />
    </Routes>
  );
}
