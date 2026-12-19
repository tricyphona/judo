<script setup>
// User administration (/admin/users): create admin/manager accounts, list users.
// Admin only — requires the admin token from /admin.
import { onMounted, ref } from 'vue'
import { createUser, listUsers } from '../api'
import { navigate } from '../router'

const token = sessionStorage.getItem('judo_admin_token') || ''
const users = ref([])
const username = ref('')
const role = ref('manager')
const password = ref('')
const club = ref('')
const error = ref('')
const msg = ref('')
const busy = ref(false)

async function loadUsers() {
  if (!token) return
  try {
    const { status, data } = await listUsers(token)
    if (status === 401) {
      navigate('/admin')
      return
    }
    if (status === 200) users.value = data.users
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
  }
}

async function submit() {
  error.value = ''
  msg.value = ''
  busy.value = true
  try {
    const { status, data } = await createUser(
      { username: username.value, role: role.value, password: password.value, club: club.value },
      token,
    )
    if (status === 401) {
      navigate('/admin')
      return
    }
    if (status !== 200) {
      error.value = data.detail || 'Could not create user.'
      return
    }
    msg.value = `Created ${data.username}.`
    username.value = password.value = club.value = ''
    await loadUsers()
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    busy.value = false
  }
}

onMounted(loadUsers)
</script>

<template>
  <section class="card">
    <template v-if="!token">
      <h2>User administration</h2>
      <p class="sub">Please log in as admin first.</p>
      <button class="mini-toggle" @click="navigate('/admin')">Go to admin login</button>
    </template>
    <template v-else>
      <h2>Create user</h2>
      <label for="newuser">Username</label>
      <input id="newuser" v-model="username" placeholder="e.g. manager1" />
      <label for="newrole">Role</label>
      <select id="newrole" v-model="role">
        <option value="manager">Manager</option>
        <option value="admin">Admin</option>
      </select>
      <label for="newpw">Password (min. 8 characters)</label>
      <input id="newpw" v-model="password" type="password" />
      <label for="newclub">Club (for managers)</label>
      <input id="newclub" v-model="club" placeholder="e.g. AV Helvetica" />
      <button :disabled="busy || !username || !password" @click="submit">
        {{ busy ? 'Creating…' : 'Create user' }}
      </button>
      <p v-if="msg" class="ok">{{ msg }}</p>
      <p v-if="error" class="error">{{ error }}</p>

      <h2 class="pw-heading">Existing users</h2>
      <ul class="match-list">
        <li v-for="u in users" :key="u.username">
          <span class="mat">{{ u.username }}</span>
          <span class="when">{{ u.role }}</span>
          <span class="opp">{{ u.club }}</span>
        </li>
      </ul>
      <button class="mini-toggle" @click="navigate('/admin')">Back to admin</button>
    </template>
  </section>
</template>
