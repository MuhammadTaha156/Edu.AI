import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import KpiCard from './KpiCard'

describe('KpiCard', () => {
  it('shows label, value, delta and helper text it is given', () => {
    render(<KpiCard label="Total Students" value="2,480" delta="+3.2%" deltaTone="positive" helper="vs last term" icon="school" />)
    expect(screen.getByText('Total Students')).toBeInTheDocument()
    expect(screen.getByText('2,480')).toHaveClass('tabular')
    expect(screen.getByText('+3.2%')).toHaveClass('text-success')
    expect(screen.getByText('vs last term')).toBeInTheDocument()
  })

  it('colours a negative delta as an error', () => {
    render(<KpiCard label="Avg. Performance" value="78.2%" delta="-0.6%" deltaTone="negative" />)
    expect(screen.getByText('-0.6%')).toHaveClass('text-error')
  })

  it('renders a status badge instead of the icon when asked', () => {
    render(<KpiCard label="Students At Risk" value="94" icon="school" badge={{ label: 'Action Needed', variant: 'danger' }} />)
    expect(screen.getByText('Action Needed')).toHaveClass('bg-danger-container')
  })

  it('does not invent a delta when none is given', () => {
    render(<KpiCard label="Total Classes" value="68" />)
    expect(screen.queryByText(/%/)).not.toBeInTheDocument()
  })
})
