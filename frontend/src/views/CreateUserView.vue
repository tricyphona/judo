<script setup>
// Create user (/admin/users/new): form for a new admin or manager account.
import { onMounted, ref } from 'vue'
import { createUser, getClubs } from '../api'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'
import ComboBox from '../components/ComboBox.vue'
import { apiMessage, message, messageText, t } from '../i18n'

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
      if (!clubs.value.length) clubsNote.value = message('createUser.noClubs')
    } else {
      clubsNote.value = message('createUser.clubsUnavailable')
    }
  } catch {
    clubsNote.value = message('createUser.clubsUnavailable')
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
      error.value = apiMessage(data.detail, 'createUser.failed')
      return
    }
    msg.value = message('createUser.created', { username: data.username })
    username.value = password.value = club.value = ''
  } catch {
    error.value = message('common.genericError')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PageNav back-to="/admin/users" :back-label="t('nav.backUsers')" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>{{ t('users.createUser') }}</h2>
      <p class="sub">{{ t('common.loginFirst', { role: t('common.roleAdmin') }) }}</p>
    </template>
    <template v-else>
      <h2>{{ t('users.createUser') }}</h2>
      <label for="newuser">{{ t('common.username') }}</label>
      <input id="newuser" v-model="username" :placeholder="t('createUser.usernamePlaceholder')" />
      <label for="newrole">{{ t('createUser.role') }}</label>
      <select id="newrole" v-model="role">
        <option value="manager">{{ t('createUser.roleManager') }}</option>
        <option value="admin">{{ t('createUser.roleAdmin') }}</option>
      </select>
      <label for="newpw">{{ t('common.passwordMin') }}</label>
      <input id="newpw" v-model="password" type="password" />
      <label for="newclub">{{ t('createUser.clubOptional') }}</label>
      <ComboBox
        v-model="club"
        :options="clubs"
        input-id="newclub"
        :placeholder="t('createUser.clubSearch')"
      />
      <p v-if="clubs.length" class="sub">{{ t('createUser.clubHelp') }}</p>
      <p v-else-if="clubsNote" class="sub">{{ messageText(clubsNote) }}</p>
      <button :disabled="busy || !username || !password" @click="submit">
        {{ busy ? t('createUser.creating') : t('users.createUser') }}
      </button>
      <p v-if="msg" class="ok">{{ messageText(msg) }}</p>
      <p v-if="error" class="error">{{ messageText(error) }}</p>
    </template>
  </section>
</template>
