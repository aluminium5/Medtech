import type { ButtonHTMLAttributes, ReactNode } from 'react'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'amber'

const variants: Record<Variant, string> = {
  primary:
    'bg-steel text-white border-steel hover:bg-steel-hover disabled:bg-nardo disabled:border-nardo',
  secondary:
    'bg-panel text-steel border-line-strong hover:border-steel hover:bg-steel-soft',
  ghost: 'bg-transparent text-ink-soft border-transparent hover:bg-canvas-deep hover:text-ink',
  danger: 'bg-danger-soft text-danger border-[#e0c4c4] hover:bg-[#edd5d5]',
  amber: 'bg-amber text-white border-amber hover:bg-amber-ink',
}

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant
  children: ReactNode
  icon?: ReactNode
}

/** Interactive square-corner buttons — no pill / round legends. */
export function Button({
  variant = 'primary',
  children,
  icon,
  className = '',
  type = 'button',
  ...rest
}: Props) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2 border px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${variants[variant]} ${className}`}
      {...rest}
    >
      {icon}
      {children}
    </button>
  )
}
