export function PageHeader({ eyebrow, title, intro }: { eyebrow: string; title: string; intro?: string }) {
  return (
    <header className="mb-8">
      <p className="eyebrow">{eyebrow}</p>
      <h1 className="mt-1 text-[clamp(1.7rem,3.4vw,2.4rem)] font-extrabold tracking-[-0.025em]">{title}</h1>
      {intro && <p className="mt-3 max-w-[60ch] text-muted">{intro}</p>}
    </header>
  )
}
