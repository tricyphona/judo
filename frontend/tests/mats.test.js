import assert from 'node:assert/strict'
import test from 'node:test'
import {
  FINAL_MAT_PENDING,
  isKnownMat,
  knownMatNumbers,
  matLabel,
} from '../src/mats.js'

test('mat zero is a placeholder, not a known mat', () => {
  assert.equal(isKnownMat(0), false)
  assert.equal(isKnownMat(1), true)
  assert.equal(isKnownMat(-1), false)
  assert.equal(isKnownMat(1.5), false)
})

test('known mat numbers exclude placeholders, deduplicate, and sort', () => {
  assert.deepEqual(knownMatNumbers([0, 3, 1, 3, 2, 0]), [1, 2, 3])
  assert.deepEqual(knownMatNumbers([0, 0]), [])
})

test('labels hide mat zero without hiding the assignment', () => {
  assert.equal(matLabel(0), 'Mat TBD')
  assert.equal(matLabel(4), 'Mat 4')
})

test('the pending message does not display mat zero', () => {
  assert.doesNotMatch(FINAL_MAT_PENDING, /mat\s*0/i)
  assert.ok(FINAL_MAT_PENDING.length > 0)
})
