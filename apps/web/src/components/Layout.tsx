import { FilePlus2, Home, ListChecks, LogOut, Menu, User, UserCog, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";
import { token } from "../api";
import { BrandMark } from "./ui";

const GROUPS = [
  {
    label: "Overview",
    items: [
      { to: "/", label: "Home", icon: Home, end: true },
      { to: "/jobs/new", label: "New job", icon: FilePlus2, end: false },
    ],
  },
  {
    label: "Your record",
    items: [
      { to: "/profile", label: "Profile", icon: User, end: true },
      { to: "/profile/facts", label: "Facts", icon: ListChecks, end: false },
    ],
  },
];

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `relative flex items-center gap-3 h-[42px] px-3 rounded-lg text-sm font-medium transition-colors ${
    isActive
      ? "bg-teal/35 text-white before:content-[''] before:absolute before:-left-3 before:top-2 before:bottom-2 before:w-[3px] before:rounded-r before:bg-brass"
      : "text-white/80 hover:bg-rail-elevated hover:text-white"
  }`;

export function Layout() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  if (!token.get()) return <Navigate to="/sign-in" replace />;

  const signOut = () => {
    token.clear();
    navigate("/sign-in");
  };

  return (
    <div className="min-h-screen lg:flex">
      <header className="sticky top-0 z-25 flex h-14 items-center justify-between border-b border-rail-line bg-rail px-4 text-white lg:hidden">
        <Link to="/" className="flex items-center gap-3" onClick={() => setOpen(false)}>
          <BrandMark />
          <span className="font-serif text-lg font-semibold tracking-[-0.015em]">KnapResume</span>
        </Link>
        <button
          type="button"
          className="grid size-10 place-items-center rounded-lg hover:bg-rail-elevated"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X size={20} strokeWidth={1.5} /> : <Menu size={20} strokeWidth={1.5} />}
        </button>
      </header>

      {open && <div className="fixed inset-0 z-28 bg-ink-900/55 lg:hidden" onClick={() => setOpen(false)} aria-hidden="true" />}

      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-[248px] shrink-0 flex-col border-r border-rail-line bg-rail text-white transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
        aria-label="Sidebar"
      >
        <Link to="/" className="flex items-center gap-3 border-b border-rail-line px-5 py-5" onClick={() => setOpen(false)}>
          <BrandMark />
          <div>
            <div className="font-serif text-lg font-semibold leading-[22px] tracking-[-0.015em]">KnapResume</div>
            <div className="text-xs text-rail-muted">Fact-grounded resumes</div>
          </div>
        </Link>

        <nav className="flex flex-1 flex-col gap-6 overflow-y-auto px-3 py-5" aria-label="Main">
          {GROUPS.map((group) => (
            <div key={group.label}>
              <div className="mb-1.5 px-3 text-xs font-medium tracking-[0.02em] text-rail-muted">{group.label}</div>
              <ul className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon, end }) => (
                  <li key={to}>
                    <NavLink to={to} end={end} className={linkCls} onClick={() => setOpen(false)}>
                      <Icon size={18} strokeWidth={1.6} />
                      <span>{label}</span>
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>

        <div className="space-y-0.5 border-t border-rail-line p-3">
          <NavLink to="/account" className={linkCls} onClick={() => setOpen(false)}>
            <UserCog size={18} strokeWidth={1.6} />
            <span>Account</span>
          </NavLink>
          <button
            type="button"
            onClick={signOut}
            className="flex h-10 w-full cursor-pointer items-center gap-3 rounded-lg px-3 text-sm font-medium text-rail-muted transition-colors hover:bg-rail-elevated hover:text-white"
          >
            <LogOut size={18} strokeWidth={1.6} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-5 py-6 pb-16 lg:px-12 lg:py-9 lg:pb-18">
        <div className="mx-auto max-w-[1160px]">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
