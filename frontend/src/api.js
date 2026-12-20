// Thin fetch wrappers around the backend API. Each returns { status, data };
// network failures throw, callers decide how to present errors.

async function postJson(url, body, headers = {}) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  return { status: res.status, data }
}

export function playerLogin(name) {
  return postJson('/api/login', { name })
}

export function adminLogin(username, password) {
  return postJson('/api/admin/login', { username, password })
}

export async function uploadSchedule(file, token) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/admin/upload', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  })
  const data = await res.json().catch(() => ({}))
  return { status: res.status, data }
}

export function changeAdminPassword(currentPassword, newPassword, token) {
  return postJson(
    '/api/admin/password',
    { current_password: currentPassword, new_password: newPassword },
    { Authorization: `Bearer ${token}` },
  )
}

export function changeManagerPassword(currentPassword, newPassword, token) {
  return postJson(
    '/api/manager/password',
    { current_password: currentPassword, new_password: newPassword },
    { Authorization: `Bearer ${token}` },
  )
}

async function getJson(url, token) {
  const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } })
  const data = await res.json().catch(() => ({}))
  return { status: res.status, data }
}

export function listUsers(token) {
  return getJson('/api/admin/users', token)
}

export function createUser(user, token) {
  return postJson('/api/admin/users', user, { Authorization: `Bearer ${token}` })
}

export function deleteUsers(usernames, token) {
  return postJson('/api/admin/users/delete', { usernames }, { Authorization: `Bearer ${token}` })
}

export function getClubs(token) {
  return getJson('/api/admin/clubs', token)
}

export function resetUserPassword(username, newPassword, token) {
  return postJson(
    '/api/admin/users/reset-password',
    { username, new_password: newPassword },
    { Authorization: `Bearer ${token}` },
  )
}

export function managerLogin(username, password) {
  return postJson('/api/manager/login', { username, password })
}

export function getManagerPlayers(token) {
  return getJson('/api/manager/players', token)
}
