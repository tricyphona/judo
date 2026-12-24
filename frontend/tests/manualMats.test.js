import assert from 'node:assert/strict'
import test from 'node:test'
import { loadManualMats, saveManualMats } from '../src/manualMats.js'

function mockStorage(initial = null) {
  let value = initial
  const keys = []
  return {
    keys,
    getItem(key) {
      keys.push(key)
      return value
    },
    setItem(key, next) {
      keys.push(key)
      value = String(next)
    },
    read() {
      return value
    },
  }
}

test('missing saved state follows the default highlight', () => {
  const storage = mockStorage()
  assert.equal(loadManualMats(storage), null)
  assert.deepEqual(storage.keys, ['judo_mgr_manual_mats'])
})

test('saved mats are restored and deduplicated', () => {
  const storage = mockStorage('[1,3,3,9]')
  assert.deepEqual(loadManualMats(storage), [1, 3, 9])
})

test('an explicitly empty selection stays different from the default', () => {
  const storage = mockStorage('[]')
  const restored = loadManualMats(storage)
  assert.deepEqual(restored, [])
  assert.notEqual(restored, null)
})

test('malformed or wrong-type state falls back to the default', () => {
  for (const saved of ['{bad json', '{}', '"mat"', 'null']) {
    assert.equal(loadManualMats(mockStorage(saved)), null)
  }
})

test('invalid mat numbers fall back to the default', () => {
  const storage = mockStorage('[1,"2",0,-1,1.5,null]')
  assert.equal(loadManualMats(storage), null)
})

test('saved selections round-trip, including empty and default states', () => {
  const storage = mockStorage()

  saveManualMats(storage, [2, 4])
  assert.equal(storage.read(), '[2,4]')
  assert.deepEqual(loadManualMats(storage), [2, 4])

  saveManualMats(storage, [])
  assert.equal(storage.read(), '[]')
  assert.deepEqual(loadManualMats(storage), [])

  saveManualMats(storage, null)
  assert.equal(storage.read(), 'null')
  assert.equal(loadManualMats(storage), null)
})
