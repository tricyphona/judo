<script setup>
// Admin part (/admin): password login, then Excel upload.
import { onMounted, ref } from 'vue'
import { adminLogin, uploadSchedule } from '../api'
import { consumeAuthNotice } from '../authNotice'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'

const adminToken = ref(sessionStorage.getItem('judo_admin_token') || '')
const adminUsername = ref('')
const adminPassword = ref('')
const adminError = ref('')
const authNotice = ref('')
const adminBusy = ref(false)
const uploadFile = ref(null)
const fileInput = ref(null)
const uploadMsg = ref('')

onMounted(() => {
  authNotice.value = consumeAuthNotice(sessionStorage)
})

async function login() {
  adminBusy.value = true
  adminError.value = ''
  authNotice.value = ''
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
  <PageNav back-label="Back to player page" :logout="adminToken ? logout : null" />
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

      <div class="btn-row admin-actions">
        <button class="btn-secondary" @click="navigate('/admin/users')">Manage users</button>
        <button class="btn-secondary" @click="navigate('/admin/password')">Change password</button>
      </div>
    </template>
    <p v-if="authNotice" class="sub">{{ authNotice }}</p>
    <p v-if="adminError" class="error">{{ adminError }}</p>
  </section>
</template>
