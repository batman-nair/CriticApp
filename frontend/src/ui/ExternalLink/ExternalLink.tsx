import type { ReactNode } from 'react'
import { cx } from '../../lib/cx'
import { Icon } from '../Icon/Icon'
import { VisuallyHidden } from '../VisuallyHidden/VisuallyHidden'
import styles from './ExternalLink.module.css'

interface ExternalLinkProps {
  href: string
  children: ReactNode
  className?: string
}

/** A link to another site. It opens in a new tab, and says so. */
export function ExternalLink({ href, children, className }: ExternalLinkProps) {
  return (
    <a
      className={cx(styles.root, className)}
      href={href}
      target="_blank"
      rel="noopener noreferrer"
    >
      {children}
      <Icon name="external-link" size={14} />
      {/* So the name reads "… (opens in a new tab)". */}{' '}
      <VisuallyHidden>(opens in a new tab)</VisuallyHidden>
    </a>
  )
}
