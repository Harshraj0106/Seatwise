import { Link, type RouteObject } from "react-router";

import { RequireAdmin, RequireAuth } from "./auth/guards";
import { AppShell } from "./components/AppShell";
import { AdminPage } from "./pages/AdminPage";
import { EventFormPage } from "./pages/EventFormPage";
import { EventsPage } from "./pages/EventsPage";
import { LoginPage } from "./pages/LoginPage";
import { MyBookingsPage } from "./pages/MyBookingsPage";
import { RegisterPage } from "./pages/RegisterPage";

export const routes: RouteObject[] = [
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  {
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <EventsPage /> },
      { path: "bookings", element: <MyBookingsPage /> },
      { path: "admin", element: <RequireAdmin><AdminPage /></RequireAdmin> },
      { path: "admin/events/new", element: <RequireAdmin><EventFormPage /></RequireAdmin> },
      { path: "admin/events/:id/edit", element: <RequireAdmin><EventFormPage /></RequireAdmin> },
    ],
  },
  {
    path: "*",
    element: (
      <main className="mx-auto max-w-lg px-4 py-24 text-center">
        <h1 className="font-display text-5xl font-extrabold">No such page</h1>
        <p className="mt-3 text-ink-soft">The link may be old or mistyped.</p>
        <Link to="/" className="mt-6 inline-block font-semibold underline underline-offset-4">
          Go to events
        </Link>
      </main>
    ),
  },
];
