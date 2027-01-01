import assert from 'node:assert/strict'
import test from 'node:test'
import { consumeAuthNotice, setAuthNotice } from '../src/authNotice.js'

function mockStorage() {
  const values = new Map()
  return {
    getItem(key) {
      return values.has(key) ? values.get(key) : null
    },
    setItem(key, value) {
      values.set(key, String(value))
    },
    removeItem(key) {
      values.delete(key)
    },
  }
}

test('a login notice is consumed exactly once', () => {
  const storage = mockStorage()
  setAuthNotice(storage, 'Please log in again.')
  assert.equal(consumeAuthNotice(storage), 'Please log in again.')
  assert.equal(consumeAuthNotice(storage), '')
})

test('consuming an empty notice is a no-op', () => {
  const storage = mockStorage()
  assert.equal(consumeAuthNotice(storage), '')
})
