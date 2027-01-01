<script setup>
// User administration (/admin/users): list users, reset passwords, delete accounts.
// Creating users happens on /admin/users/new. Admin only — requires the admin token.
import { onMounted, ref } from 'vue'
import { deleteUsers, listUsers, resetUserPassword } from '../api'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'
import { apiMessage, message, messageText, t } from '../i18n'

const token = sessionStorage.getItem('judo_admin_token') || ''
const users = ref([])
const error = ref('')
const msg = ref('')
const busy = ref(false)
const deleteMode = ref(false)
const selected = ref([])
const resetTarget = ref('')
const resetPw = ref('')
const resetBusy = ref(false)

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

function startReset(name) {
  resetTarget.value = name
  resetPw.value = ''
  error.value = ''
  msg.value = ''
}

async function submitReset() {
  if (!resetTarget.value || !resetPw.value) return
  error.value = ''
  msg.value = ''
  resetBusy.value = true
  try {
    const { status, data } = await resetUserPassword(resetTarget.value, resetPw.value, token)
    if (status === 401) {
      navigate('/admin')
      return
    }
    if (status !== 200) {
      error.value = apiMessage(data.detail, 'users.resetFailed')
      return
    }
    msg.value = message('users.resetSuccess', { target: resetTarget.value })
    resetTarget.value = ''
    resetPw.value = ''
  } catch {
    error.value = message('common.genericError')
  } finally {
    resetBusy.value = false
  }
}

async function removeSelected() {
  if (!selected.value.length) return
  if (!confirm(t('users.confirmDelete', { count: selected.value.length }))) return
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
      error.value = apiMessage(data.detail, 'users.deleteFailed')
      return
    }
    msg.value = message('users.deleted', { count: data.deleted })
    selected.value = []
    deleteMode.value = false
    await loadUsers()
  } catch {
    error.value = message('common.genericError')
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
    error.value = message('common.genericError')
  }
}

onMounted(loadUsers)

function logout() {
  sessionStorage.removeItem('judo_admin_token')
  navigate('/admin')
}
</script>

<template>
  <PageNav back-to="/admin" :back-label="t('nav.backAdmin')" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>{{ t('users.title') }}</h2>
      <p class="sub">{{ t('common.loginFirst', { role: t('common.roleAdmin') }) }}</p>
    </template>
    <template v-else>
      <p v-if="error" class="error">{{ messageText(error) }}</p>
      <p v-if="msg" class="ok">{{ messageText(msg) }}</p>

      <div class="list-header">
        <h2>{{ t('users.existing') }}</h2>
        <div class="list-actions">
          <button class="btn-green" @click="navigate('/admin/users/new')">＋ {{ t('users.createUser') }}</button>
          <button class="btn-danger-outline" @click="toggleDeleteMode">
            {{ deleteMode ? t('users.cancelDelete') : t('users.deleteUsers') }}
          </button>
        </div>
      </div>
      <ul class="match-list">
        <li v-for="u in users" :key="u.username">
          <input
            v-if="deleteMode"
            type="checkbox"
            class="user-check"
            :checked="selected.includes(u.username)"
            :disabled="u.username.toLowerCase() === ownUsername.toLowerCase()"
            :title="u.username.toLowerCase() === ownUsername.toLowerCase() ? t('users.ownAccountDelete') : ''"
            @change="toggleSelect(u.username)"
          />
          <span class="mat">{{ u.username }}</span>
          <span class="when">{{ t(u.role === 'admin' ? 'common.roleAdmin' : 'common.roleManager') }}</span>
          <span class="opp">{{ u.club }}</span>
          <button
            v-if="!deleteMode && u.username.toLowerCase() !== ownUsername.toLowerCase()"
            class="mini-toggle row-action"
            @click="startReset(u.username)"
          >
            {{ t('users.resetPassword') }}
          </button>
        </li>
      </ul>
      <div v-if="resetTarget" class="reset-form">
        <label for="resetpw">{{ t('users.newPasswordFor', { target: resetTarget }) }}</label>
        <input id="resetpw" v-model="resetPw" type="password" @keyup.enter="submitReset" />
        <button :disabled="resetBusy || resetPw.length < 8" @click="submitReset">
          {{ resetBusy ? t('common.saving') : t('users.setNewPassword') }}
        </button>
        <button class="mini-toggle" @click="resetTarget = ''">{{ t('common.cancel') }}</button>
      </div>
      <button
        v-if="deleteMode"
        class="btn-danger"
        :disabled="busy || !selected.length"
        @click="removeSelected"
      >
        {{ t('users.deleteSelected', { count: selected.length }) }}
      </button>
    </template>
  </section>
</template>
