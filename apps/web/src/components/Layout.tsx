import { FileText, Home, LogOut, User, UserCog, ListChecks } from "lucide-react";
import { NavLink, Navigate, Outlet, Link, useNavigate } from "react-router-dom";
import { token } from "../api";

const NAV = [
  { to: "/", label: "Home", icon: Home, end: true },
  { to: "/profile", label: "Profile", icon: User, end: true },
  { to: "/profile/facts", label: "Facts", icon: ListChecks, end: false },
  { to: "/jobs/new", label: "New job", icon: FileText, end: false },
  { to: "/account", label: "Account", icon: UserCog, end: false },
];

export function Layout() {
  const navigate = useNavigate();
  if (!token.get()) return <Navigate to="/sign-in" replace />;
  return (
    <>
      <header className="topbar">
        <Link to="/">KnapResume</Link>
        <div className="row">
          <Link to="/account">Account</Link>
          <button
            className="btn btn-ghost"
            style={{ color: "#fff" }}
            onClick={() => {
              token.clear();
              navigate("/sign-in");
            }}
          >
            <LogOut size={20} strokeWidth={1.5} /> Sign out
          </button>
        </div>
      </header>
      <div className="shell">
        <nav className="sidenav" aria-label="Main">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end}>
              <Icon size={20} strokeWidth={1.5} /> {label}
            </NavLink>
          ))}
        </nav>
        <main className="content">
          <div className="content-inner">
            <Outlet />
          </div>
        </main>
      </div>
    </>
  );
}
