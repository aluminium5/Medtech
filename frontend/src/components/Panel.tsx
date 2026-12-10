import type { ReactNode } from 'react'

type Props = {
  title?: string
  subtitle?: string
  action?: ReactNode
  children: ReactNode
  className?: string
  flush?: boolean
}

export function Panel({ title, subtitle, action, children, className = '', flush }: Props) {
  return (
    <section className={`border border-line bg-panel shadow-[0_1px_0_rgb(0_0_0/0.03)] ${className}`}>
      {(title || action) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3">
          <div>
            {title && <h2 className="text-sm font-semibold tracking-wide text-ink">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-mute">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      <div className={flush ? '' : 'p-4'}>{children}</div>
    </section>
  )
}
