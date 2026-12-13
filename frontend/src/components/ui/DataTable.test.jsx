import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import DataTable from './DataTable'
import Pagination from './Pagination'
import { pageRange, pageWindow } from './paginationUtils'

const COLUMNS = [
  { key: 'name', header: 'Name' },
  { key: 'marks', header: 'Marks', numeric: true, render: (r) => `${r.marks}%` },
]
const ROWS = [
  { id: 1, name: 'Sample A', marks: 82 },
  { id: 2, name: 'Sample B', marks: 55 },
]

describe('DataTable', () => {
  it('renders column headers and one row per record', () => {
    render(<DataTable caption="Sample table" columns={COLUMNS} rows={ROWS} />)
    expect(screen.getByRole('table', { name: 'Sample table' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Name' })).toBeInTheDocument()
    expect(screen.getAllByRole('row')).toHaveLength(3) // header + 2 rows
    expect(screen.getByText('Sample B')).toBeInTheDocument()
  })

  it('uses a custom renderer and tabular alignment for numeric columns', () => {
    render(<DataTable columns={COLUMNS} rows={ROWS} />)
    const cell = screen.getByText('82%')
    expect(cell).toHaveClass('tabular', 'text-right')
  })

  it('shows the empty state when there are no rows', () => {
    render(<DataTable columns={COLUMNS} rows={[]} />)
    expect(screen.getByText('No records found')).toBeInTheDocument()
  })

  it('accepts a custom empty state', () => {
    render(<DataTable columns={COLUMNS} rows={[]} emptyState={<p>Nothing matches your filters</p>} />)
    expect(screen.getByText('Nothing matches your filters')).toBeInTheDocument()
  })

  it('shows skeleton rows and marks the table busy while loading, without showing the empty state', () => {
    render(<DataTable columns={COLUMNS} rows={[]} loading loadingRows={3} />)
    expect(screen.getByRole('table')).toHaveAttribute('aria-busy', 'true')
    expect(screen.getAllByRole('row')).toHaveLength(4)
    expect(screen.queryByText('No records found')).not.toBeInTheDocument()
  })

  it('calls onRowClick with the row', async () => {
    const onRowClick = vi.fn()
    render(<DataTable columns={COLUMNS} rows={ROWS} onRowClick={onRowClick} />)
    await userEvent.click(within(screen.getAllByRole('row')[1]).getByText('Sample A'))
    expect(onRowClick).toHaveBeenCalledWith(ROWS[0])
  })
})

describe('pagination helpers', () => {
  it('builds a window with ellipses', () => {
    expect(pageWindow(1, 1)).toEqual([1])
    expect(pageWindow(1, 5)).toEqual([1, 2, null, 5])
    expect(pageWindow(5, 20)).toEqual([1, null, 4, 5, 6, null, 20])
    expect(pageWindow(20, 20)).toEqual([1, null, 19, 20])
    expect(pageWindow(2, 3)).toEqual([1, 2, 3])
  })

  it('computes the visible range', () => {
    expect(pageRange(1, 10, 0)).toEqual({ from: 0, to: 0 })
    expect(pageRange(1, 10, 25)).toEqual({ from: 1, to: 10 })
    expect(pageRange(3, 10, 25)).toEqual({ from: 21, to: 25 })
  })
})

describe('Pagination', () => {
  it('shows the range, marks the current page and pages forward', async () => {
    const onPageChange = vi.fn()
    render(<Pagination page={2} pageSize={10} total={95} onPageChange={onPageChange} noun="students" />)
    expect(screen.getByText('Showing 11–20 of 95 students')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Page 2' })).toHaveAttribute('aria-current', 'page')
    await userEvent.click(screen.getByRole('button', { name: /Next/ }))
    expect(onPageChange).toHaveBeenCalledWith(3)
  })

  it('disables Previous on the first page and Next on the last', () => {
    const { rerender } = render(<Pagination page={1} pageSize={10} total={20} onPageChange={() => {}} />)
    expect(screen.getByRole('button', { name: /Previous/ })).toBeDisabled()
    rerender(<Pagination page={2} pageSize={10} total={20} onPageChange={() => {}} />)
    expect(screen.getByRole('button', { name: /Next/ })).toBeDisabled()
  })
})
