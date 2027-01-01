<script setup>
// Admin part (/admin): password login, then Excel upload.
import { onMounted, ref } from 'vue'
import { adminLogin, uploadSchedule } from '../api'
import { consumeAuthNotice } from '../authNotice'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'
import { apiMessage, message, messageText, t } from '../i18n'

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
      adminError.value = message('common.wrongCredentials')
      return
    }
    if (status !== 200) throw new Error('inloggen mislukt')
    adminToken.value = data.token
    sessionStorage.setItem('judo_admin_token', data.token)
    adminUsername.value = ''
    adminPassword.value = ''
  } catch {
    adminError.value = message('common.genericError')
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
      adminError.value = message('common.sessionExpired')
      return
    }
    if (status !== 200) {
      adminError.value = apiMessage(data.detail, 'admin.uploadFailed')
      return
    }
    uploadMsg.value = message('admin.uploadedPlayers', { count: data.matches })
    uploadFile.value = null
    if (fileInput.value) fileInput.value.value = ''
  } catch {
    adminError.value = message('common.genericError')
  } finally {
    adminBusy.value = false
  }
}
</script>

<template>
  <PageNav :back-label="t('nav.backPlayers')" :logout="adminToken ? logout : null" />
  <section class="card">
    <template v-if="!adminToken">
      <h2>{{ t('admin.loginTitle') }}</h2>
      <label for="adminuser">{{ t('common.username') }}</label>
      <input
        id="adminuser"
        v-model="adminUsername"
        placeholder="admin"
        @keyup.enter="login"
      />
      <label for="adminpw">{{ t('common.password') }}</label>
      <input
        id="adminpw"
        v-model="adminPassword"
        type="password"
        @keyup.enter="login"
      />
      <button :disabled="adminBusy || !adminUsername || !adminPassword" @click="login">
        {{ adminBusy ? t('common.loggingIn') : t('common.login') }}
      </button>
    </template>
    <template v-else>
      <h2>{{ t('admin.uploadTitle') }}</h2>
      <p class="sub">{{ t('admin.uploadInstructions') }}</p>
      <input
        ref="fileInput"
        type="file"
        accept=".xls,.xlsx,.xlsm"
        @change="uploadFile = $event.target.files[0]"
      />
      <button :disabled="adminBusy || !uploadFile" @click="upload">
        {{ adminBusy ? t('admin.uploading') : t('admin.uploadExcel') }}
      </button>
      <p v-if="uploadMsg" class="ok">{{ messageText(uploadMsg) }}</p>

      <div class="btn-row admin-actions">
        <button class="btn-secondary" @click="navigate('/admin/users')">{{ t('admin.manageUsers') }}</button>
        <button class="btn-secondary" @click="navigate('/admin/password')">{{ t('common.changePassword') }}</button>
      </div>
    </template>
    <p v-if="authNotice" class="sub">{{ messageText(authNotice) }}</p>
    <p v-if="adminError" class="error">{{ messageText(adminError) }}</p>
  </section>
</template>
