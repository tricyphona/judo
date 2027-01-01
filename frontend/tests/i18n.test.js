import assert from 'node:assert/strict'
import test from 'node:test'
import { watchEffect } from 'vue'
import {
  STORAGE_KEY,
  apiMessage,
  detectLocale,
  locale,
  message,
  messageText,
  setLocale,
  t,
  translations,
} from '../src/i18n.js'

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

function translationKeys(value, prefix = '') {
  return Object.entries(value).flatMap(([key, nested]) => {
    const path = prefix ? `${prefix}.${key}` : key
    return nested && typeof nested === 'object'
      ? translationKeys(nested, path)
      : [path]
  })
}

test('locale detection defaults to Dutch and accepts only supported saved values', () => {
  const storage = mockStorage()
  assert.equal(detectLocale(storage), 'nl')
  storage.setItem(STORAGE_KEY, 'en')
  assert.equal(detectLocale(storage), 'en')
  storage.setItem(STORAGE_KEY, 'de')
  assert.equal(detectLocale(storage), 'nl')
})

test('setLocale persists the choice and changes translations', () => {
  const storage = mockStorage()
  setLocale('en', storage)
  assert.equal(locale.value, 'en')
  assert.equal(storage.getItem(STORAGE_KEY), 'en')
  assert.equal(t('nav.logout'), 'Log out')
  setLocale('nl', storage)
  assert.equal(locale.value, 'nl')
  assert.equal(storage.getItem(STORAGE_KEY), 'nl')
  assert.equal(t('nav.logout'), 'Uitloggen')
  setLocale('unsupported', storage)
  assert.equal(locale.value, 'nl')
})

test('translations react immediately when the locale changes', () => {
  setLocale('nl', null)
  let rendered = ''
  const stop = watchEffect(() => {
    rendered = t('nav.logout')
  }, { flush: 'sync' })
  setLocale('en', null)
  assert.equal(rendered, 'Log out')
  setLocale('nl', null)
  assert.equal(rendered, 'Uitloggen')
  stop()
})

test('Dutch and English dictionaries have identical key sets', () => {
  assert.deepEqual(
    translationKeys(translations.nl).sort(),
    translationKeys(translations.en).sort(),
  )
})

test('dynamic messages follow the locale and select plural forms', () => {
  const storage = mockStorage()
  const oneUploaded = message('admin.uploadedPlayers', { count: 1 })
  const twoUploaded = message('admin.uploadedPlayers', { count: 2 })
  setLocale('nl', storage)
  assert.equal(messageText(oneUploaded), '1 speler geüpload.')
  assert.equal(messageText(twoUploaded), '2 spelers geüpload.')
  setLocale('en', storage)
  assert.equal(messageText(oneUploaded), 'Uploaded 1 player.')
  assert.equal(messageText(twoUploaded), 'Uploaded 2 players.')
  setLocale('nl', storage)
})

test('API details are localized, including nested upload errors', () => {
  setLocale('en', null)
  assert.equal(messageText(apiMessage('Speler niet gevonden')), 'Player not found')
  assert.equal(
    messageText(apiMessage('Fout in rij 3: ongeldige mat: abc')),
    'Bad row 3: Invalid mat: abc',
  )
  assert.equal(
    messageText(apiMessage([{ msg: 'Field required' }], 'admin.uploadFailed')),
    'Upload failed. Check the file and try again.',
  )
  setLocale('nl', null)
  assert.equal(messageText(apiMessage('Player not found')), 'Speler niet gevonden')
  assert.equal(
    messageText(apiMessage('Bad row 3: cannot parse time: abc')),
    'Fout in rij 3: ongeldige tijd: abc',
  )
})
