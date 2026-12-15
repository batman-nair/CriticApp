import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import { expectNoAxeViolations } from '../../test/axe'
import { ExternalLink } from './ExternalLink'

const HREF = 'https://www.imdb.com/title/tt0133093/'

it('opens its href in a new tab, without the opener or a referrer', () => {
  render(<ExternalLink href={HREF}>View on IMDb</ExternalLink>)

  const link = screen.getByRole('link')
  expect(link).toHaveAttribute('href', HREF)
  expect(link).toHaveAttribute('target', '_blank')
  const rel = link.getAttribute('rel')?.split(' ')
  expect(rel).toContain('noopener')
  expect(rel).toContain('noreferrer')
})

it('says in its name that it opens in a new tab, with the icon hidden', () => {
  render(<ExternalLink href={HREF}>View on IMDb</ExternalLink>)

  const link = screen.getByRole('link', {
    name: 'View on IMDb (opens in a new tab)',
  })
  expect(link.querySelector('svg')).toHaveAttribute('aria-hidden', 'true')
})

it('passes className through', () => {
  render(
    <ExternalLink href={HREF} className="mine">
      View on IMDb
    </ExternalLink>,
  )

  expect(screen.getByRole('link')).toHaveClass('mine')
})

it('has no axe violations', async () => {
  const { container } = render(
    <ExternalLink href={HREF}>View on IMDb</ExternalLink>,
  )

  await expectNoAxeViolations(container)
})
