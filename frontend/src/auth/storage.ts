import type { Session } from "../api/types";

const KEY = "seatwise.session";

// localStorage keeps people logged in across tabs and reloads. The trade-off (readable by
// any script on the page if XSS ever got in) is noted under Design Decisions in the README.
export function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

export function saveSession(session: Session) {
  try {
    localStorage.setItem(KEY, JSON.stringify(session));
  } catch {
    // Private mode or full storage: the session still works until the tab closes.
  }
}

export function clearSession() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // Nothing stored to clear.
  }
}
