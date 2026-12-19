<script setup>
// User administration (/admin/users): create admin/manager accounts, list users.
// Admin only — requires the admin token from /admin.
import { onMounted, ref } from 'vue'
import { createUser, deleteUsers, listUsers } from '../api'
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
const deleteMode = ref(false)
const selected = ref([])

// Own username from the JWT payload, so we can disable its checkbox.
const ownUsername = (() => {
  try {
    return JSON.parse(atob(token.split('.')[1])).sub || ''
  } catch {
    return ''
  }
})()

function toggleSelect(name) {
  selected.value = selected.value.includes(name)
    ? selected.value.filter((n) => n !== name)
    : [...selected.value, name]
}

function toggleDeleteMode() {
  deleteMode.value = !deleteMode.value
  selected.value = []
}

async function removeSelected() {
  if (!selected.value.length) return
  if (!confirm(`Delete ${selected.value.length} account(s)? This cannot be undone.`)) return
  error.value = ''
  msg.value = ''
  busy.value = true
  try {
    const { status, data } = await deleteUsers(selected.value, token)
    if (status === 401) {
      navigate('/admin')
      return
    }
    if (status !== 200) {
      error.value = data.detail || 'Could not delete users.'
      return
    }
    msg.value = `Deleted ${data.deleted} account(s).`
    selected.value = []
    deleteMode.value = false
    await loadUsers()
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    busy.value = false
  }
}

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
      <button class="mini-toggle" @click="toggleDeleteMode">
        {{ deleteMode ? 'Cancel delete' : 'Delete users…' }}
      </button>
      <ul class="match-list">
        <li v-for="u in users" :key="u.username">
          <input
            v-if="deleteMode"
            type="checkbox"
            class="user-check"
            :checked="selected.includes(u.username)"
            :disabled="u.username.toLowerCase() === ownUsername.toLowerCase()"
            :title="u.username.toLowerCase() === ownUsername.toLowerCase() ? 'You cannot delete your own account' : ''"
            @change="toggleSelect(u.username)"
          />
          <span class="mat">{{ u.username }}</span>
          <span class="when">{{ u.role }}</span>
          <span class="opp">{{ u.club }}</span>
        </li>
      </ul>
      <button
        v-if="deleteMode"
        class="btn-danger"
        :disabled="busy || !selected.length"
        @click="removeSelected"
      >
        Delete selected ({{ selected.length }})
      </button>
      <button class="mini-toggle" @click="navigate('/admin')">Back to admin</button>
    </template>
  </section>
</template>
