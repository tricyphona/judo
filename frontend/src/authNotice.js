const STORAGE_KEY = 'judo_auth_notice'

export function setAuthNotice(storage, message) {
  storage.setItem(STORAGE_KEY, message)
}

export function consumeAuthNotice(storage) {
  const message = storage.getItem(STORAGE_KEY) || ''
  if (message) storage.removeItem(STORAGE_KEY)
  return message
}
