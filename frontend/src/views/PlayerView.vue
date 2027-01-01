<script setup>
// Player part (/): judoka enters their name and sees mat + start time.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { playerLogin } from '../api'
import { MATCH_BUFFER_MIN, fmtTime, matchMinutes } from '../time'
import {
  FINAL_MAT_PENDING,
  SCHEDULE_PENDING,
  SOME_FINAL_MAT_PENDING,
  isKnownMat,
  matLabel,
  pendingMatState,
} from '../mats'
import VenueMap from '../components/VenueMap.vue'
import { apiMessage, message, messageText, t } from '../i18n'

const player = ref(localStorage.getItem('judo_player') || '')
const now = ref(new Date())
let clockTimer = null
let pollTimer = null
const nameInput = ref('')
const myMatches = ref([])
const error = ref('')
const loading = ref(false)
const hidePassed = ref(localStorage.getItem('judo_hide_passed') === '1')
const showMap = ref(localStorage.getItem('judo_show_map') !== '0') // default: visible

function toggleMap() {
  showMap.value = !showMap.value
  localStorage.setItem('judo_show_map', showMap.value ? '1' : '0')
}

let lastRefresh = 0

function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
}

function startPolling() {
  if (pollTimer || !player.value) return
  pollTimer = setInterval(refreshMyMatches, 30_000)
}

// A lookup that says "no such player" or "slow down" must stop the polling:
// continuing to hammer an unknown name is what got users rate-limited.
function clearPlayer(value) {
  stopPolling()
  player.value = ''
  myMatches.value = []
  localStorage.removeItem('judo_player')
  error.value = value
}

async function refreshMyMatches() {
  if (!player.value) return
  lastRefresh = Date.now()
  try {
    const { status, data } = await playerLogin(player.value)
    if (status === 200) { myMatches.value = data.matches; return }
    if (status === 404) {
      clearPlayer(message('player.notFoundRefresh', { name: player.value }))
      return
    }
    if (status === 429) {
      stopPolling()
      error.value = apiMessage(data.detail, 'player.tooManyPolling')
    }
  } catch {
    // silent: next poll or reload will pick it up
  }
}

function onFocus() {
  // debounce: never refresh more than once per 5 s, so focus + interval
  // can't double-fire lookups
  if (Date.now() - lastRefresh > 5000) refreshMyMatches()
}

onMounted(async () => {
  clockTimer = setInterval(() => { now.value = new Date() }, 60_000)
  window.addEventListener('focus', onFocus)
  if (player.value) await loadSchedule(player.value)
})

onBeforeUnmount(() => {
  clearInterval(clockTimer)
  stopPolling()
  window.removeEventListener('focus', onFocus)
})

async function loadSchedule(name) {
  loading.value = true
  error.value = ''
  try {
    const { status, data } = await playerLogin(name)
    if (status === 404) {
      // unknown name: clear any stale stored player so nothing keeps polling
      clearPlayer(message('player.notFound', { name }))
      return
    }
    if (status === 429) {
      error.value = apiMessage(data.detail, 'player.tooMany')
      return
    }
    if (status !== 200) throw new Error('inloggen mislukt')
    player.value = data.player
    myMatches.value = data.matches
    localStorage.setItem('judo_player', data.player)
    startPolling()
  } catch {
    error.value = message('common.genericError')
  } finally {
    loading.value = false
  }
}

function login() {
  if (nameInput.value.trim()) loadSchedule(nameInput.value.trim())
}

function toggleHidePassed() {
  hidePassed.value = !hidePassed.value
  localStorage.setItem('judo_hide_passed', hidePassed.value ? '1' : '0')
}

function logout() {
  stopPolling()
  player.value = ''
  myMatches.value = []
  nameInput.value = ''
  error.value = ''
  localStorage.removeItem('judo_player')
}

const nowMinutes = computed(() => now.value.getHours() * 60 + now.value.getMinutes())
const isPassed = (m) => matchMinutes(m) < nowMinutes.value - MATCH_BUFFER_MIN

const nextMatch = computed(
  () => myMatches.value.find((m) => !isPassed(m)) || null,
)

const visibleMyMatches = computed(() =>
  hidePassed.value ? myMatches.value.filter((m) => !isPassed(m)) : myMatches.value,
)
const matPendingState = computed(() => pendingMatState(myMatches.value))
</script>

<template>
  <!-- Login view -->
  <section v-if="!player" class="card login-card">
    <label for="name">{{ t('player.yourName') }}</label>
    <input
      id="name"
      v-model="nameInput"
      :placeholder="t('player.namePlaceholder')"
      @keyup.enter="login"
    />
    <button :disabled="loading || !nameInput.trim()" @click="login">
      {{ loading ? t('player.lookingUp') : t('player.findMatches') }}
    </button>
    <p v-if="error" class="error">{{ messageText(error) }}</p>
  </section>

  <!-- Personal schedule view -->
  <section v-else>
    <p v-if="matPendingState === 'all'" class="sub">{{ t(SCHEDULE_PENDING) }}</p>
    <p v-else-if="matPendingState === 'some'" class="sub">{{ t(SOME_FINAL_MAT_PENDING) }}</p>
    <p v-if="error" class="error banner">{{ messageText(error) }}</p>
    <div class="card highlight">
      <p class="hi">{{ t('player.hi') }} {{ player }},</p>
      <template v-if="nextMatch">
        <p v-if="isKnownMat(nextMatch.mat)" class="big">
          {{ t('player.expectedAt') }} <strong>{{ t('player.matNumber', { number: nextMatch.mat }) }}</strong>
        </p>
        <p v-else class="big">{{ t(FINAL_MAT_PENDING) }}</p>
        <p class="time">{{ t('player.at') }} <strong>{{ fmtTime(nextMatch) }}</strong></p>
        <p v-if="nextMatch.poule" class="vs">{{ t('player.poule') }} {{ nextMatch.poule }}</p>
        <VenueMap
          v-if="showMap && isKnownMat(nextMatch.mat)"
          :highlight-mat="nextMatch.mat"
          class="map-preview"
        />
      </template>
      <p v-else-if="myMatches.length">{{ t('player.allPassed') }}</p>
      <p v-else-if="!error">{{ t('player.noMatches') }}</p>
      <div class="btn-row card-actions">
        <button
          v-if="nextMatch && isKnownMat(nextMatch.mat)"
          class="btn-subtle"
          :class="{ active: showMap }"
          @click="toggleMap"
        >
          {{ showMap ? t('common.hideMap') : t('common.showMap') }}
        </button>
        <button class="ghost" @click="logout">{{ t('nav.logout') }}</button>
      </div>
    </div>

    <div v-if="myMatches.length" class="card">
      <button class="mini-toggle" @click="toggleHidePassed">
        {{ hidePassed ? t('common.showPassed') : t('common.hidePassed') }}
      </button>
      <h2>{{ t('player.yourMatches') }}</h2>
      <ul class="match-list">
        <li
          v-for="m in visibleMyMatches"
          :key="m.id"
          :class="{ passed: isPassed(m), next: m === nextMatch }"
        >
          <span class="mat">{{ matLabel(m.mat) }}</span>
          <span class="when">{{ fmtTime(m) }}</span>
          <span v-if="m.poule" class="opp">{{ m.poule }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>
