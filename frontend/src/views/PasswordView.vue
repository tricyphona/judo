<script setup>
// Password part (/admin/password): change your own password.
import { ref } from 'vue'
import { changeAdminPassword } from '../api'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'

const token = sessionStorage.getItem('judo_admin_token') || ''
const currentPw = ref('')
const newPw = ref('')
const confirmPw = ref('')
const pwMsg = ref('')
const pwError = ref('')
const pwBusy = ref(false)

function logout() {
  sessionStorage.removeItem('judo_admin_token')
  navigate('/admin')
}

async function changePassword() {
  pwError.value = ''
  pwMsg.value = ''
  if (newPw.value !== confirmPw.value) {
    pwError.value = "New passwords don't match."
    return
  }
  pwBusy.value = true
  try {
    const { status, data } = await changeAdminPassword(currentPw.value, newPw.value, token)
    if (status === 401) {
      logout()
      return
    }
    if (status !== 200) {
      pwError.value = data.detail || 'Could not change password.'
      return
    }
    pwMsg.value = 'Password updated.'
    currentPw.value = newPw.value = confirmPw.value = ''
  } catch {
    pwError.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    pwBusy.value = false
  }
}
</script>

<template>
  <PageNav back-to="/admin" back-label="Back to admin" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>Change password</h2>
      <p class="sub">Please log in as admin first.</p>
    </template>
    <template v-else>
      <h2>Change password</h2>
      <label for="curpw">Current password</label>
      <input id="curpw" v-model="currentPw" type="password" />
      <label for="newpw">New password (min. 8 characters)</label>
      <input id="newpw" v-model="newPw" type="password" />
      <label for="confirmpw">Repeat new password</label>
      <input id="confirmpw" v-model="confirmPw" type="password" @keyup.enter="changePassword" />
      <button
        :disabled="pwBusy || !currentPw || !newPw || !confirmPw"
        @click="changePassword"
      >
        {{ pwBusy ? 'Saving…' : 'Change password' }}
      </button>
      <p v-if="pwMsg" class="ok">{{ pwMsg }}</p>
      <p v-if="pwError" class="error">{{ pwError }}</p>
    </template>
  </section>
</template>
