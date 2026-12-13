import '@testing-library/jest-dom/vitest'
import { configure } from '@testing-library/react'
import { afterEach, beforeEach, expect } from 'vitest'
import { apiClient } from '../api/client'

// Pages are lazy-loaded route chunks. When many test files compile in parallel, the first import of a chunk can take
// longer than Testing Library's 1 s default for findBy/waitFor.
configure({ asyncUtilTimeout: 5000 })

/**
 * Tests never reach a real server. API modules are mocked per test file; if a screen still sends a request through
 * the real HTTP client, it is refused here and the test fails with the method and URL, so a missing mock is visible
 * instead of silently calling localhost.
 */
const unmocked = []
const realAdapter = apiClient.defaults.adapter

beforeEach(() => {
  unmocked.length = 0
  apiClient.defaults.adapter = async (config) => {
    unmocked.push(`${(config.method || 'get').toUpperCase()} ${config.url}`)
    throw new Error(`Unmocked network request in a test: ${config.method} ${config.url}`)
  }
})

afterEach(() => {
  apiClient.defaults.adapter = realAdapter
  expect(unmocked.join(', '), 'requests sent without a mock').toBe('')
})
