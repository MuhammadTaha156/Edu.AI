import { beforeEach, describe, expect, it } from 'vitest'
import { clearToken, getToken, isRemembered, setToken } from './tokenStore'

beforeEach(() => {
  clearToken()
  sessionStorage.clear()
  localStorage.clear()
})

describe('token storage (decision D-16)', () => {
  it('keeps the token in sessionStorage by default', () => {
    setToken('abc')
    expect(sessionStorage.getItem('eduai.accessToken')).toBe('abc')
    expect(localStorage.getItem('eduai.accessToken')).toBeNull()
    expect(getToken()).toBe('abc')
    expect(isRemembered()).toBe(false)
  })

  it('uses localStorage only when "remember me" is chosen', () => {
    setToken('abc', { remember: true })
    expect(localStorage.getItem('eduai.accessToken')).toBe('abc')
    expect(sessionStorage.getItem('eduai.accessToken')).toBeNull()
    expect(isRemembered()).toBe(true)
  })

  it('never leaves a token in both places', () => {
    setToken('first', { remember: true })
    setToken('second')
    expect(localStorage.getItem('eduai.accessToken')).toBeNull()
    expect(sessionStorage.getItem('eduai.accessToken')).toBe('second')
  })

  it('reads a token stored by an earlier page load', () => {
    sessionStorage.setItem('eduai.accessToken', 'from-before')
    expect(getToken()).toBe('from-before')
  })

  it('clears both stores', () => {
    setToken('abc', { remember: true })
    clearToken()
    expect(getToken()).toBeNull()
    expect(localStorage.getItem('eduai.accessToken')).toBeNull()
    expect(sessionStorage.getItem('eduai.accessToken')).toBeNull()
  })

  it('falls back to memory when storage is blocked, without throwing', () => {
    const original = Storage.prototype.setItem
    Storage.prototype.setItem = () => {
      throw new Error('blocked')
    }
    try {
      expect(() => setToken('mem')).not.toThrow()
      expect(getToken()).toBe('mem')
    } finally {
      Storage.prototype.setItem = original
    }
  })
})
