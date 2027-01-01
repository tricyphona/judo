<script setup>
// Password part (/admin/password or /manager/password): change your own password.
// A successful change revokes the current token, so return to the login page.
import { ref } from 'vue'
import { changeAdminPassword, changeManagerPassword } from '../api'
import { setAuthNotice } from '../authNotice'
import { navigate } from '../router'
import PageNav from '../components/PageNav.vue'
import { apiMessage, message, messageText, t } from '../i18n'

const props = defineProps({
  role: { type: String, default: 'admin' },
})
const isManager = props.role === 'manager'
const tokenKey = isManager ? 'judo_manager_token' : 'judo_admin_token'
const token = sessionStorage.getItem(tokenKey) || ''
const backTo = isManager ? '/manager' : '/admin'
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

function redirectToLogin(notice) {
  setAuthNotice(sessionStorage, notice)
  logout()
}

async function changePassword() {
  pwError.value = ''
  if (newPw.value !== confirmPw.value) {
    pwError.value = message('password.mismatch')
    return
  }
  pwBusy.value = true
  try {
    const { status, data } = await changePasswordRequest(currentPw.value, newPw.value, token)
    if (status === 401) {
      redirectToLogin('common.sessionExpired')
      return
    }
    if (status !== 200) {
      pwError.value = apiMessage(data.detail, 'password.failed')
      return
    }
    currentPw.value = newPw.value = confirmPw.value = ''
    redirectToLogin('password.changed')
  } catch {
    pwError.value = message('common.genericError')
  } finally {
    pwBusy.value = false
  }
}
</script>

<template>
  <PageNav :back-to="backTo" :back-label="t(isManager ? 'nav.backManager' : 'nav.backAdmin')" :logout="token ? logout : null" />
  <section class="card">
    <template v-if="!token">
      <h2>{{ t('common.changePassword') }}</h2>
      <p class="sub">{{ t('common.loginFirst', { role: t(isManager ? 'common.roleManager' : 'common.roleAdmin') }) }}</p>
    </template>
    <template v-else>
      <h2>{{ t('common.changePassword') }}</h2>
      <label for="curpw">{{ t('password.current') }}</label>
      <input id="curpw" v-model="currentPw" type="password" />
      <label for="newpw">{{ t('password.newMin') }}</label>
      <input id="newpw" v-model="newPw" type="password" />
      <label for="confirmpw">{{ t('password.repeat') }}</label>
      <input id="confirmpw" v-model="confirmPw" type="password" @keyup.enter="changePassword" />
      <button
        :disabled="pwBusy || !currentPw || !newPw || !confirmPw"
        @click="changePassword"
      >
        {{ pwBusy ? t('common.saving') : t('common.changePassword') }}
      </button>
      <p v-if="pwError" class="error">{{ messageText(pwError) }}</p>
    </template>
  </section>
</template>
