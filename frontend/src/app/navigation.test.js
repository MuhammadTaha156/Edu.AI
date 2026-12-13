import { describe, expect, it } from 'vitest'
import { ROLES } from '../lib/constants'
import { EXTRA_PAGES, NAV_ITEMS, designFor, getNavItemsForRole, titleFor } from './navigation'

const keys = (role) => getNavItemsForRole(role).map((i) => i.key)

describe('navigation matrix (implementation_plan.md 8.3)', () => {
  it('gives the administrator everything including Users & Teachers', () => {
    expect(keys(ROLES.ADMIN)).toEqual([
      'dashboard', 'students', 'classes', 'attendance', 'assignments', 'examinations', 'analytics',
      'predictions', 'at-risk', 'interventions', 'reports', 'users', 'settings',
    ])
  })

  it('gives the teacher everything except user management', () => {
    expect(keys(ROLES.TEACHER)).not.toContain('users')
    expect(keys(ROLES.TEACHER)).toEqual(expect.arrayContaining(['students', 'attendance', 'at-risk', 'reports', 'interventions']))
  })

  it('limits the student to their own records and no staff areas', () => {
    expect(keys(ROLES.STUDENT)).toEqual([
      'dashboard', 'attendance', 'assignments', 'examinations', 'analytics', 'predictions', 'interventions', 'settings',
    ])
    for (const staffOnly of ['students', 'classes', 'at-risk', 'reports', 'users']) {
      expect(keys(ROLES.STUDENT)).not.toContain(staffOnly)
    }
  })

  it('every role has a dashboard and settings', () => {
    for (const role of Object.values(ROLES)) {
      expect(keys(role)).toEqual(expect.arrayContaining(['dashboard', 'settings']))
    }
  })
})

describe('navigation table integrity', () => {
  const all = [...NAV_ITEMS, ...EXTRA_PAGES]

  it('has unique keys and paths', () => {
    expect(new Set(all.map((p) => p.key)).size).toBe(all.length)
    expect(new Set(all.map((p) => p.path)).size).toBe(all.length)
  })

  it('assigns every page to a phase 1-16, with roles, a summary and documented endpoints', () => {
    for (const page of all) {
      expect(page.phase).toBeGreaterThanOrEqual(1)
      expect(page.phase).toBeLessThanOrEqual(16)
      expect(page.roles.length).toBeGreaterThan(0)
      expect(page.summary.length).toBeGreaterThan(10)
      expect(page.endpoints.length).toBeGreaterThan(0)
      for (const endpoint of page.endpoints) expect(endpoint).toMatch(/^(GET|POST|PUT|PATCH|DELETE) \/api\/v1\//)
    }
  })

  it('marks the ML pages as pending', () => {
    expect(NAV_ITEMS.filter((p) => p.mlPending).map((p) => p.key)).toEqual(['predictions', 'at-risk'])
  })

  it('resolves role-specific titles and design references for the dashboard', () => {
    const dashboard = NAV_ITEMS.find((p) => p.key === 'dashboard')
    expect(titleFor(dashboard, ROLES.ADMIN)).toBe('Administrator Dashboard')
    expect(titleFor(dashboard, ROLES.STUDENT)).toBe('Student Dashboard')
    expect(designFor(dashboard, ROLES.TEACHER)).toBe('edu.ai_teacher_dashboard')
  })

  it('reports no design reference for pages that are design additions', () => {
    expect(designFor(NAV_ITEMS.find((p) => p.key === 'interventions'), ROLES.TEACHER)).toBeNull()
  })
})
