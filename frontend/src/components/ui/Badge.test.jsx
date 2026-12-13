import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { PERFORMANCE_CATEGORY_VARIANT, RISK_LEVEL_VARIANT } from '../../lib/constants'
import Badge from './Badge'

describe('Badge', () => {
  it('renders its text', () => {
    render(<Badge>Active</Badge>)
    expect(screen.getByText('Active')).toBeInTheDocument()
  })

  it.each([
    ['success', 'bg-success-container'],
    ['warning', 'bg-warning-container'],
    ['danger', 'bg-danger-container'],
    ['primary', 'bg-primary-fixed'],
    ['neutral', 'bg-surface-container'],
  ])('variant %s uses %s', (variant, expected) => {
    render(<Badge variant={variant}>Label</Badge>)
    expect(screen.getByText('Label')).toHaveClass(expected)
  })

  it('hides the optional dot from assistive technology', () => {
    const { container } = render(
      <Badge variant="danger" dot>
        High
      </Badge>,
    )
    expect(container.querySelector('[aria-hidden="true"]')).toBeInTheDocument()
  })
})

describe('category and risk mappings', () => {
  it('keeps performance category and risk level as separate scales', () => {
    expect(Object.keys(PERFORMANCE_CATEGORY_VARIANT)).toEqual(['At Risk', 'Average', 'Good'])
    expect(Object.keys(RISK_LEVEL_VARIANT)).toEqual(['High', 'Medium', 'Low'])
    // "At Risk" is a category, never a risk level
    expect(RISK_LEVEL_VARIANT['At Risk']).toBeUndefined()
  })
})
