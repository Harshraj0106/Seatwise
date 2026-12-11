// Client-side checks only save a round trip; the API re-validates everything.

export type Errors<K extends string> = Partial<Record<K, string>>;

export function emailError(value: string) {
  if (!value.trim()) return "Enter your email";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim())) return "Enter a valid email address";
  return undefined;
}

export function hasErrors(errors: Record<string, string | undefined>) {
  return Object.values(errors).some(Boolean);
}
