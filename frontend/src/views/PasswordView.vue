<script setup>
// Password part (/admin/password or /manager/password): change your own password.
// A successful change revokes the current token, so return to the login page.
import { ref } from 'vue'
import { changeAdminPassword, changeManagerPassword } from '../api'
import { setAuthNotice } from '../authNotice'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'

const props = defineProps({
  role: { type: String, default: 'admin' },
})
const isManager = props.role === 'manager'
const tokenKey = isManager ? 'judo_manager_token' : 'judo_admin_token'
const token = sessionStorage.getItem(tokenKey) || ''
const backTo = isManager ? '/manager' : '/admin'
const backLabel = isManager ? 'Back to manager' : 'Back to admin'
const changePasswordRequest = isManager ? changeManagerPassword : changeAdminPassword
const currentPw = ref('')
const newPw = ref('')
const confirmPw = ref('')
const pwError = ref('')
const pwBusy = ref(false)

function logout() {
  sessionStorage.removeItem(tokenKey)
  navigate(backTo)
}

function redirectToLogin(message) {
  setAuthNotice(sessionStorage, message)
  logout()
}

async function changePassword() {
  pwError.value = ''
  if (newPw.value !== confirmPw.value) {
    pwError.value = "New passwords don't match."
    return
  }
  pwBusy.value = true
  try {
    const { status, data } = await changePasswordRequest(currentPw.value, newPw.value, token)
    if (status === 401) {
      redirectToLogin('Session expired. Please log in again.')
      return
    }
    if (status !== 200) {
      pwError.value = data.detail || 'Could not change password.'
      return
    }
    currentPw.value = newPw.value = confirmPw.value = ''
    redirectToLogin('Password updated. Please log in again with your new password.')
  } catch {
    pwError.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    pwBusy.value = false
  }
}
</script>

<template>
  <PageNav :back-to="backTo" :back-label="backLabel" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>Change password</h2>
      <p class="sub">Please log in as {{ isManager ? 'manager' : 'admin' }} first.</p>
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
      <p v-if="pwError" class="error">{{ pwError }}</p>
    </template>
  </section>
</template>
