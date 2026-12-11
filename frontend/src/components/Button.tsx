import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "light" | "quiet" | "danger";

const styles: Record<Variant, string> = {
  primary: "bg-ink text-white hover:bg-ink/90",
  light: "bg-paper text-ink hover:bg-paper/90", // on a coloured surface, like the featured stub
  quiet: "bg-transparent text-ink ring-1 ring-line hover:bg-haze",
  danger: "bg-danger text-white hover:bg-danger/90",
};

export function Button({
  variant = "primary",
  busy = false,
  className = "",
  children,
  disabled,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; busy?: boolean }) {
  return (
    <button
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${styles[variant]} ${className}`}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      {...rest}
    >
      {children}
    </button>
  );
}
