<script setup>
// Admin part (/admin): password login, then Excel upload.
import { ref } from 'vue'
import { adminLogin, changeAdminPassword, uploadSchedule } from '../api'
import { navigate } from '../router'

const adminToken = ref(sessionStorage.getItem('judo_admin_token') || '')
const adminUsername = ref('')
const adminPassword = ref('')
const adminError = ref('')
const adminBusy = ref(false)
const uploadFile = ref(null)
const fileInput = ref(null)
const uploadMsg = ref('')
const currentPw = ref('')
const newPw = ref('')
const confirmPw = ref('')
const pwMsg = ref('')
const pwError = ref('')
const pwBusy = ref(false)

async function login() {
  adminBusy.value = true
  adminError.value = ''
  try {
    const { status, data } = await adminLogin(adminUsername.value, adminPassword.value)
    if (status === 401) {
      adminError.value = 'Wrong username or password.'
      return
    }
    if (status !== 200) throw new Error('login failed')
    adminToken.value = data.token
    sessionStorage.setItem('judo_admin_token', data.token)
    adminUsername.value = ''
    adminPassword.value = ''
  } catch {
    adminError.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    adminBusy.value = false
  }
}

function logout() {
  adminToken.value = ''
  sessionStorage.removeItem('judo_admin_token')
  uploadMsg.value = ''
  uploadFile.value = null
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
    const { status, data } = await changeAdminPassword(currentPw.value, newPw.value, adminToken.value)
    if (status === 401) {
      logout()
      adminError.value = 'Session expired. Please log in again.'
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

async function upload() {
  if (!uploadFile.value) return
  adminBusy.value = true
  adminError.value = ''
  uploadMsg.value = ''
  try {
    const { status, data } = await uploadSchedule(uploadFile.value, adminToken.value)
    if (status === 401) {
      logout()
      adminError.value = 'Session expired. Please log in again.'
      return
    }
    if (status !== 200) {
      adminError.value = data.detail || 'Upload failed. Check the file and try again.'
      return
    }
    uploadMsg.value = `Uploaded ${data.matches} players.`
    uploadFile.value = null
    if (fileInput.value) fileInput.value.value = ''
  } catch {
    adminError.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    adminBusy.value = false
  }
}
</script>

<template>
  <section class="card">
    <template v-if="!adminToken">
      <h2>Admin login</h2>
      <label for="adminuser">Username</label>
      <input
        id="adminuser"
        v-model="adminUsername"
        placeholder="admin"
        @keyup.enter="login"
      />
      <label for="adminpw">Password</label>
      <input
        id="adminpw"
        v-model="adminPassword"
        type="password"
        @keyup.enter="login"
      />
      <button :disabled="adminBusy || !adminUsername || !adminPassword" @click="login">
        {{ adminBusy ? 'Logging in…' : 'Log in' }}
      </button>
    </template>
    <template v-else>
      <h2>Upload schedule</h2>
      <p class="sub">Excel with columns A start time, B club, D class-poule, F first name, G last name, H mat.</p>
      <input
        ref="fileInput"
        type="file"
        accept=".xls,.xlsx,.xlsm"
        @change="uploadFile = $event.target.files[0]"
      />
      <button :disabled="adminBusy || !uploadFile" @click="upload">
        {{ adminBusy ? 'Uploading…' : 'Upload Excel' }}
      </button>
      <p v-if="uploadMsg" class="ok">{{ uploadMsg }}</p>
      <button class="ghost" @click="logout">Log out</button>

      <h2 class="pw-heading">Change password</h2>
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
      <button class="mini-toggle" @click="navigate('/admin/users')">Manage users</button>
    </template>
    <p v-if="adminError" class="error">{{ adminError }}</p>
    <button class="mini-toggle" @click="navigate('/')">Back to player page</button>
  </section>
</template>
