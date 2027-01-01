import assert from 'node:assert/strict'
import test from 'node:test'
import {
  FINAL_MAT_PENDING,
  SCHEDULE_PENDING,
  SOME_FINAL_MAT_PENDING,
  isKnownMat,
  knownMatNumbers,
  matLabel,
  pendingMatState,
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

test('pending state distinguishes all, some, and no placeholder entries', () => {
  assert.equal(pendingMatState([]), 'none')
  assert.equal(pendingMatState([{ mat: 0 }, { mat: 0 }]), 'all')
  assert.equal(pendingMatState([{ mat: 0 }, { mat: 2 }]), 'some')
  assert.equal(pendingMatState([{ mat: 1 }, { mat: 2 }]), 'none')
})

test('schedule banners explain the pending state without showing mat zero', () => {
  for (const message of [SCHEDULE_PENDING, SOME_FINAL_MAT_PENDING]) {
    assert.doesNotMatch(message, /mat\s*0/i)
    assert.ok(message.length > 0)
  }
  assert.match(SCHEDULE_PENDING, /schema wordt nog gemaakt/)
})
