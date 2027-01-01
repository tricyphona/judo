<script setup>
// Manager part (/manager): team managers log in and see an overview of their
// own club's players — time, mat, name — with sort, mat filter and search.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { getManagerPlayers, managerLogin } from '../api'
import { consumeAuthNotice } from '../authNotice'
import { navigate } from '../router'
import { MATCH_BUFFER_MIN, fmtTime, matchMinutes } from '../time'
import { loadManualMats, saveManualMats } from '../manualMats'
import {
  SCHEDULE_PENDING,
  SOME_FINAL_MAT_PENDING,
  knownMatNumbers,
  matLabel,
  pendingMatState,
} from '../mats'
import PageNav from '../components/PageNav.vue'
import VenueMap from '../components/VenueMap.vue'
import { message, messageText, t } from '../i18n'

const token = ref(sessionStorage.getItem('judo_manager_token') || '')
const username = ref('')
const password = ref('')
const error = ref('')
const authNotice = ref('')
const busy = ref(false)

const club = ref('')
const players = ref([])
const now = ref(new Date())
let clockTimer = null
let pollTimer = null

const sortBy = ref('time')
const sortDir = ref(1)
const matFilter = ref(0)
const search = ref('')
const showControls = ref(false)
const hidePassed = ref(localStorage.getItem('judo_mgr_hide_passed') === '1')
const showMap = ref(localStorage.getItem('judo_mgr_show_map') !== '0') // default: visible
const highlightPlayers = ref(localStorage.getItem('judo_mgr_highlight') === '1') // default: off

function toggleMap() {
  showMap.value = !showMap.value
  localStorage.setItem('judo_mgr_show_map', showMap.value ? '1' : '0')
}

function toggleHighlight() {
  highlightPlayers.value = !highlightPlayers.value
  localStorage.setItem('judo_mgr_highlight', highlightPlayers.value ? '1' : '0')
  manualMats.value = null // back to the default highlight
  saveManualMats(localStorage, manualMats.value)
}

// Manual per-mat highlighting: null = follow the default (Highlight my mats
// setting); an array = explicit set of highlighted mats, toggled by clicking.
// Explicit sets are persisted so they survive a page reload.
const manualMats = ref(loadManualMats(localStorage))

const effectiveHighlight = computed(() =>
  manualMats.value !== null
    ? manualMats.value
    : highlightPlayers.value ? playerMats.value : [],
)

function onMatClick(n) {
  if (manualMats.value === null) manualMats.value = [...effectiveHighlight.value]
  manualMats.value = manualMats.value.includes(n)
    ? manualMats.value.filter((m) => m !== n)
    : [...manualMats.value, n]
  saveManualMats(localStorage, manualMats.value)
}

function resetHighlight() {
  manualMats.value = null
  saveManualMats(localStorage, manualMats.value)
}

function toggleHidePassed() {
  hidePassed.value = !hidePassed.value
  localStorage.setItem('judo_mgr_hide_passed', hidePassed.value ? '1' : '0')
}

async function login() {
  busy.value = true
  error.value = ''
  authNotice.value = ''
  try {
    const { status, data } = await managerLogin(username.value, password.value)
    if (status === 401) {
      error.value = message('common.wrongCredentials')
      return
    }
    if (status !== 200) throw new Error('inloggen mislukt')
    token.value = data.token
    sessionStorage.setItem('judo_manager_token', data.token)
    username.value = password.value = ''
    await loadPlayers()
  } catch {
    error.value = message('common.genericError')
  } finally {
    busy.value = false
  }
}

function logout() {
  token.value = ''
  sessionStorage.removeItem('judo_manager_token')
  players.value = []
  club.value = ''
}

async function loadPlayers() {
  if (!token.value) return
  try {
    const { status, data } = await getManagerPlayers(token.value)
    if (status === 401) {
      logout()
      error.value = message('common.sessionExpired')
      return
    }
    if (status === 200) {
      club.value = data.club
      players.value = data.players
    }
  } catch {
    // silent: next poll or reload will pick it up
  }
}

onMounted(() => {
  authNotice.value = consumeAuthNotice(sessionStorage)
  clockTimer = setInterval(() => { now.value = new Date() }, 60_000)
  pollTimer = setInterval(loadPlayers, 30_000)
  window.addEventListener('focus', loadPlayers)
  if (token.value) loadPlayers()
})

onBeforeUnmount(() => {
  clearInterval(clockTimer)
  clearInterval(pollTimer)
  window.removeEventListener('focus', loadPlayers)
})

const mats = computed(() => knownMatNumbers(players.value.map((p) => p.mat)))

// Known mats where this club has players expected — mat 0 stays off the map.
const playerMats = computed(() => mats.value)
const matPendingState = computed(() => pendingMatState(players.value))

const nowMinutes = computed(() => now.value.getHours() * 60 + now.value.getMinutes())
const isPassed = (p) => matchMinutes(p) < nowMinutes.value - MATCH_BUFFER_MIN

const activeConfigLabel = computed(() => {
  const parts = []
  if (sortBy.value !== 'time' || sortDir.value !== 1) {
    parts.push(`${t(sortBy.value === 'mat' ? 'common.mat' : 'common.time')} ${sortDir.value === 1 ? '↑' : '↓'}`)
  }
  if (matFilter.value) parts.push(t('mat.number', { number: matFilter.value }))
  return parts.join(' · ')
})

const visiblePlayers = computed(() => {
  let list = players.value
  const q = search.value.trim().toLowerCase()
  if (q) {
    // Search overrides ALL filters: matches are always displayed, including
    // passed ones and regardless of mat filter or hide-passed.
    list = list.filter((p) => p.name.toLowerCase().includes(q))
  } else {
    if (matFilter.value) list = list.filter((p) => p.mat === matFilter.value)
    if (hidePassed.value) list = list.filter((p) => !isPassed(p))
  }
  const key =
    sortBy.value === 'mat'
      ? (p) => [p.mat, matchMinutes(p)]
      : (p) => [matchMinutes(p), p.mat]
  return [...list].sort((a, b) => {
    const ka = key(a)
    const kb = key(b)
    for (let i = 0; i < ka.length; i++) {
      if (ka[i] !== kb[i]) return (ka[i] - kb[i]) * sortDir.value
    }
    return 0
  })
})

function toggleSort(key) {
  if (sortBy.value === key) sortDir.value *= -1
  else {
    sortBy.value = key
    sortDir.value = 1
  }
}
</script>

<template>
  <PageNav :back-label="t('nav.backPlayers')" :logout="token ? logout : null">
    <template #actions>
      <button v-if="token" class="btn-back" @click="navigate('/manager/password')">
        {{ t('common.changePassword') }}
      </button>
    </template>
  </PageNav>
  <!-- Manager login -->
  <section v-if="!token" class="card">
    <h2>{{ t('manager.loginTitle') }}</h2>
    <p v-if="authNotice" class="sub">{{ messageText(authNotice) }}</p>
    <label for="mgruser">{{ t('common.username') }}</label>
    <input id="mgruser" v-model="username" @keyup.enter="login" />
    <label for="mgrpw">{{ t('common.password') }}</label>
    <input id="mgrpw" v-model="password" type="password" @keyup.enter="login" />
    <button :disabled="busy || !username || !password" @click="login">
      {{ busy ? t('common.loggingIn') : t('common.login') }}
    </button>
    <p v-if="error" class="error">{{ messageText(error) }}</p>
  </section>

  <!-- Club overview -->
  <section v-else>
    <p v-if="error" class="error banner">{{ messageText(error) }}</p>
    <div class="card">
      <h2>{{ club || t('manager.yourPlayers') }}</h2>
      <p v-if="matPendingState === 'all'" class="sub">{{ t(SCHEDULE_PENDING) }}</p>
      <p v-else-if="matPendingState === 'some'" class="sub">{{ t(SOME_FINAL_MAT_PENDING) }}</p>
      <div class="btn-row manager-map-actions">
        <button class="btn-subtle" :class="{ active: showMap }" @click="toggleMap">
          {{ showMap ? t('common.hideMap') : t('common.showMap') }}
        </button>
        <button
          v-if="showMap"
          class="btn-subtle"
          :class="{ active: highlightPlayers }"
          @click="toggleHighlight"
          :title="t('manager.highlightTitle')"
        >
          {{ t('manager.highlightMyMats') }}
        </button>
        <button
          v-if="showMap && manualMats !== null"
          class="btn-subtle"
          @click="resetHighlight"
          :title="t('manager.resetHighlightTitle')"
        >
          {{ t('manager.resetHighlight') }}
        </button>
      </div>
      <VenueMap
        v-if="showMap"
        :highlight-mat="effectiveHighlight"
        selectable
        class="manager-map"
        @mat-click="onMatClick"
      />
      <p v-if="showMap" class="sub">{{ t('manager.mapClickHint') }}</p>
      <input v-model="search" :placeholder="t('manager.searchPlaceholder')" class="search" />
      <div class="btn-row manager-actions">
        <button
          class="btn-secondary"
          :class="{ active: showControls }"
          @click="showControls = !showControls"
        >
          {{ t('manager.sortFilter') }} {{ showControls ? '−' : '+' }}
          <span v-if="activeConfigLabel" class="config-summary">{{ activeConfigLabel }}</span>
        </button>
        <button
          class="btn-outline"
          :class="{ active: hidePassed }"
          @click="toggleHidePassed"
        >
          {{ hidePassed ? t('common.showPassed') : t('common.hidePassed') }}
        </button>
      </div>
      <div v-show="showControls" class="controls">
        <div class="btn-row">
          <button class="chip" :class="{ active: sortBy === 'mat' }" @click="toggleSort('mat')">
            {{ t('common.mat') }}{{ sortBy === 'mat' ? (sortDir === 1 ? ' ↑' : ' ↓') : '' }}
          </button>
          <button class="chip" :class="{ active: sortBy === 'time' }" @click="toggleSort('time')">
            {{ t('common.time') }}{{ sortBy === 'time' ? (sortDir === 1 ? ' ↑' : ' ↓') : '' }}
          </button>
        </div>
        <div class="btn-row">
          <button class="chip" :class="{ active: matFilter === 0 }" @click="matFilter = 0">
            {{ t('manager.allMats') }}
          </button>
          <button
            v-for="mat in mats"
            :key="mat"
            class="chip"
            :class="{ active: matFilter === mat }"
            @click="matFilter = mat"
          >
            {{ matLabel(mat) }}
          </button>
        </div>
      </div>
      <ul class="match-list">
        <li v-for="p in visiblePlayers" :key="p.name" :class="{ passed: isPassed(p) }">
          <span class="mat">{{ matLabel(p.mat) }}</span>
          <span class="when">{{ fmtTime(p) }}</span>
          <span class="opp">{{ p.name }}<span v-if="p.poule" class="poule"> · {{ p.poule }}</span></span>
        </li>
      </ul>
      <p v-if="!visiblePlayers.length" class="sub">{{ t('manager.noPlayers') }}</p>
    </div>
  </section>
</template>
