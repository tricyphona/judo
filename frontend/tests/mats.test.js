import assert from 'node:assert/strict'
import test from 'node:test'
import { setLocale, t } from '../src/i18n.js'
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

test('labels hide mat zero without hiding the assignment in both languages', () => {
  setLocale('nl', null)
  assert.equal(matLabel(0), 'Mat nog niet bekend')
  assert.equal(matLabel(4), 'Mat 4')
  setLocale('en', null)
  assert.equal(matLabel(0), 'Mat TBD')
  assert.equal(matLabel(4), 'Mat 4')
  setLocale('nl', null)
})

test('the pending message does not display mat zero', () => {
  setLocale('nl', null)
  const message = t(FINAL_MAT_PENDING)
  assert.doesNotMatch(message, /mat\s*0/i)
  assert.ok(message.length > 0)
})

test('pending state distinguishes all, some, and no placeholder entries', () => {
  assert.equal(pendingMatState([]), 'none')
  assert.equal(pendingMatState([{ mat: 0 }, { mat: 0 }]), 'all')
  assert.equal(pendingMatState([{ mat: 0 }, { mat: 2 }]), 'some')
  assert.equal(pendingMatState([{ mat: 1 }, { mat: 2 }]), 'none')
})

test('schedule banners explain the pending state without showing mat zero', () => {
  setLocale('nl', null)
  for (const key of [SCHEDULE_PENDING, SOME_FINAL_MAT_PENDING]) {
    const message = t(key)
    assert.doesNotMatch(message, /mat\s*0/i)
    assert.ok(message.length > 0)
  }
  assert.match(t(SCHEDULE_PENDING), /schema wordt nog gemaakt/)
  setLocale('en', null)
  assert.match(t(SCHEDULE_PENDING), /schedule is still being created/)
  setLocale('nl', null)
})
