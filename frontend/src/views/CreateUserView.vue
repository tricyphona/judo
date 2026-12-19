<script setup>
// Create user (/admin/users/new): form for a new admin or manager account.
import { onMounted, ref } from 'vue'
import { createUser, getClubs } from '../api'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'
import ComboBox from '../components/ComboBox.vue'

const token = sessionStorage.getItem('judo_admin_token') || ''
const username = ref('')
const role = ref('manager')
const password = ref('')
const club = ref('')
const clubs = ref([])
const error = ref('')
const msg = ref('')
const busy = ref(false)
const clubsNote = ref('')

function logout() {
  sessionStorage.removeItem('judo_admin_token')
  navigate('/admin')
}

onMounted(async () => {
  if (!token) return
  try {
    const { status, data } = await getClubs(token)
    if (status === 401) {
      navigate('/admin')  // session expired -> log in again
      return
    }
    if (status === 200) {
      clubs.value = data.clubs
      if (!clubs.value.length) clubsNote.value = 'No clubs in the uploaded sheet yet.'
    } else {
      clubsNote.value = 'Club suggestions unavailable — type the club name manually.'
    }
  } catch {
    clubsNote.value = 'Club suggestions unavailable — type the club name manually.'
  }
})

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
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PageNav back-to="/admin/users" back-label="Back to users" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>Create user</h2>
      <p class="sub">Please log in as admin first.</p>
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
      <label for="newclub">Club (for managers, optional)</label>
      <ComboBox
        v-model="club"
        :options="clubs"
        input-id="newclub"
        placeholder="Type to search clubs…"
      />
      <p v-if="clubs.length" class="sub">Suggestions come from the uploaded Excel (column B). Free text is also allowed.</p>
      <p v-else-if="clubsNote" class="sub">{{ clubsNote }}</p>
      <button :disabled="busy || !username || !password" @click="submit">
        {{ busy ? 'Creating…' : 'Create user' }}
      </button>
      <p v-if="msg" class="ok">{{ msg }}</p>
      <p v-if="error" class="error">{{ error }}</p>
    </template>
  </section>
</template>
