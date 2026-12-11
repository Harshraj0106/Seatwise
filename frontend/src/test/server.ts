import { setupServer } from "msw/node";

// Tests register their own handlers with server.use(); there are no global defaults,
// so each test states exactly which API responses it depends on.
export const server = setupServer();
