import type { ReactNode } from "react";

/**
 * The auth screens are a ticket: the form is the body, the brand sits on the stub,
 * split by the same perforation the event tickets use.
 */
export function AuthLayout({ title, children, footer }: { title: string; children: ReactNode; footer: ReactNode }) {
  return (
    <main className="flex min-h-dvh items-center justify-center px-4 py-10">
      <div className="flex w-full max-w-3xl flex-col overflow-hidden rounded-2xl bg-paper shadow-[0_1px_0_var(--color-line)] md:flex-row-reverse">
        <div className="flex items-end justify-between gap-4 bg-ink px-6 py-6 text-white md:w-60 md:flex-col md:items-start md:py-10">
          <p className="font-display text-5xl leading-none font-extrabold md:text-6xl">Seatwise</p>
          <p className="max-w-40 text-sm text-white/75 md:mt-auto">Concerts, talks, matches and plays across India.</p>
        </div>
        <span aria-hidden className="perf at-md" />
        <section className="flex-1 px-6 py-8 sm:px-10 sm:py-10">
          <h1 className="font-display text-4xl font-bold">{title}</h1>
          <div className="mt-6">{children}</div>
          <div className="mt-6 text-sm text-ink-soft">{footer}</div>
        </section>
      </div>
    </main>
  );
}
