import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router";

import type { User } from "../api/types";
import { makeClient, Providers } from "../Providers";
import { routes } from "../routes";
import { saveSession } from "../auth/storage";
import { sessionFor } from "./fixtures";

/** Render the real app at a URL, optionally already logged in as `as`. */
export function renderApp(path: string, { as }: { as?: User } = {}) {
  if (as) saveSession(sessionFor(as));
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  const view = render(
    <Providers client={makeClient({ retryDelay: 0 })}>
      <RouterProvider router={router} />
    </Providers>,
  );
  return { ...view, router, user: userEvent.setup() };
}
