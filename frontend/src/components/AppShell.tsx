import { NavLink, Outlet } from "react-router";

import { useAuth } from "../auth/AuthProvider";

const link = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-2 text-sm font-semibold transition-colors ${
    isActive ? "bg-white/15 text-white" : "text-white/75 hover:text-white"
  }`;

export function AppShell() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-dvh">
      <header className="bg-ink text-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <NavLink to="/" className="font-display text-3xl leading-none font-extrabold">
            Seatwise
          </NavLink>
          <nav aria-label="Main" className="order-3 -mx-3 flex w-full gap-1 sm:order-none sm:mx-0 sm:w-auto">
            <NavLink to="/" end className={link}>
              Events
            </NavLink>
            <NavLink to="/bookings" className={link}>
              My bookings
            </NavLink>
            {user?.role === "admin" && (
              <NavLink to="/admin" className={link}>
                Admin
              </NavLink>
            )}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="hidden text-white/75 sm:inline">{user?.name}</span>
            <button
              onClick={logout}
              className="rounded-md px-3 py-2 font-semibold text-white ring-1 ring-white/30 hover:bg-white/10"
            >
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
        <Outlet />
      </main>
    </div>
  );
}
