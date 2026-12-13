import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'
import Tabs, { TabPanel } from './Tabs'

const TABS = [
  { id: 'a', label: 'Alpha' },
  { id: 'b', label: 'Beta' },
  { id: 'c', label: 'Gamma', count: 3 },
]

function Harness() {
  const [value, setValue] = useState('a')
  return (
    <>
      <Tabs tabs={TABS} value={value} onChange={setValue} idPrefix="t" label="Demo tabs" />
      {TABS.map((t) => (
        <TabPanel key={t.id} idPrefix="t" tab={t.id} active={value === t.id}>
          Content {t.label}
        </TabPanel>
      ))}
    </>
  )
}

describe('Tabs', () => {
  it('exposes a tablist with the first tab selected and only its panel visible', () => {
    render(<Harness />)
    expect(screen.getByRole('tablist', { name: 'Demo tabs' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Alpha' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tab', { name: 'Beta' })).toHaveAttribute('aria-selected', 'false')
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Content Alpha')
  })

  it('switches tab on click and links the panel to its tab', async () => {
    render(<Harness />)
    await userEvent.click(screen.getByRole('tab', { name: 'Beta' }))
    expect(screen.getByRole('tab', { name: 'Beta' })).toHaveAttribute('aria-selected', 'true')
    const panel = screen.getByRole('tabpanel')
    expect(panel).toHaveTextContent('Content Beta')
    expect(panel).toHaveAttribute('aria-labelledby', screen.getByRole('tab', { name: 'Beta' }).id)
  })

  it('moves with the arrow keys, wraps around, and supports Home and End', async () => {
    render(<Harness />)
    screen.getByRole('tab', { name: 'Alpha' }).focus()
    await userEvent.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Beta' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tab', { name: 'Beta' })).toHaveFocus()
    await userEvent.keyboard('{End}')
    expect(screen.getByRole('tab', { name: /Gamma/ })).toHaveAttribute('aria-selected', 'true')
    await userEvent.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Alpha' })).toHaveAttribute('aria-selected', 'true')
    await userEvent.keyboard('{ArrowLeft}')
    expect(screen.getByRole('tab', { name: /Gamma/ })).toHaveAttribute('aria-selected', 'true')
    await userEvent.keyboard('{Home}')
    expect(screen.getByRole('tab', { name: 'Alpha' })).toHaveAttribute('aria-selected', 'true')
  })

  it('only the selected tab is in the tab order', () => {
    render(<Harness />)
    expect(screen.getByRole('tab', { name: 'Alpha' })).toHaveAttribute('tabindex', '0')
    expect(screen.getByRole('tab', { name: 'Beta' })).toHaveAttribute('tabindex', '-1')
  })

  it('shows an optional count next to the label', () => {
    render(<Harness />)
    expect(screen.getByRole('tab', { name: /Gamma/ })).toHaveTextContent('(3)')
  })
})
