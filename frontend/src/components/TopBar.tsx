import { useAuth } from "../auth/AuthContext";

export function TopBar() {
  const { user, signOut } = useAuth();
  return (
    <header className="topbar">
      <span className="topbar__name">Northstar Contracts</span>
      <span className="topbar__sample" title="All contracts, suppliers and people are fictional sample data">
        Sample data
      </span>
      {user && (
        <div className="topbar__user">
          <span>
            {user.full_name}
            <span className="topbar__role">
              {user.role === "PROCUREMENT_USER" ? "Procurement" : "Business owner"}
            </span>
          </span>
          <button type="button" className="btn btn--on-dark" onClick={() => signOut("signed-out")}>
            Sign out
          </button>
        </div>
      )}
    </header>
  );
}
