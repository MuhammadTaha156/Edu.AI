import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Button from './Button'

describe('Button', () => {
  it('renders its label and calls onClick', async () => {
    const onClick = vi.fn()
    render(<Button onClick={onClick}>Save</Button>)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(onClick).toHaveBeenCalledTimes(1)
  })

  it('defaults to type="button" so it never submits a form by accident', () => {
    render(<Button>Plain</Button>)
    expect(screen.getByRole('button', { name: 'Plain' })).toHaveAttribute('type', 'button')
  })

  it('is disabled and marked busy while loading, and ignores clicks', async () => {
    const onClick = vi.fn()
    render(
      <Button loading onClick={onClick}>
        Saving
      </Button>,
    )
    const button = screen.getByRole('button', { name: 'Saving' })
    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('aria-busy', 'true')
    await userEvent.click(button)
    expect(onClick).not.toHaveBeenCalled()
  })

  it('can render as a link with the same styling', () => {
    render(
      <Button as="a" href="/somewhere">
        Go
      </Button>,
    )
    expect(screen.getByRole('link', { name: 'Go' })).toHaveAttribute('href', '/somewhere')
  })

  it('uses the primary indigo style by default and the secondary style on request', () => {
    const { rerender } = render(<Button>One</Button>)
    expect(screen.getByRole('button')).toHaveClass('bg-primary-container')
    rerender(<Button variant="secondary">One</Button>)
    expect(screen.getByRole('button')).toHaveClass('border-outline-variant')
  })
})
