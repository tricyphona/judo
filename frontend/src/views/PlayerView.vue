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
function clearPlayer(message) {
  stopPolling()
  player.value = ''
  myMatches.value = []
  localStorage.removeItem('judo_player')
  error.value = message
}

async function refreshMyMatches() {
  if (!player.value) return
  lastRefresh = Date.now()
  try {
    const { status, data } = await playerLogin(player.value)
    if (status === 200) { myMatches.value = data.matches; return }
    if (status === 404) {
      clearPlayer(`No player found named "${player.value}". Check the spelling or look up again.`)
      return
    }
    if (status === 429) {
      stopPolling()
      error.value = data.detail || 'Too many requests — polling paused. Reload to retry.'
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
      clearPlayer(`No player found named "${name}". Check the spelling.`)
      return
    }
    if (status === 429) {
      error.value = data.detail || 'Too many requests. Please wait a moment and try again.'
      return
    }
    if (status !== 200) throw new Error('login failed')
    player.value = data.player
    myMatches.value = data.matches
    localStorage.setItem('judo_player', data.player)
    startPolling()
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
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
    <label for="name">Your name</label>
    <input
      id="name"
      v-model="nameInput"
      placeholder="e.g. Anna de Vries"
      @keyup.enter="login"
    />
    <button :disabled="loading || !nameInput.trim()" @click="login">
      {{ loading ? 'Looking you up…' : 'Find my matches' }}
    </button>
    <p v-if="error" class="error">{{ error }}</p>
  </section>

  <!-- Personal schedule view -->
  <section v-else>
    <p v-if="matPendingState === 'all'" class="sub">{{ SCHEDULE_PENDING }}</p>
    <p v-else-if="matPendingState === 'some'" class="sub">{{ SOME_FINAL_MAT_PENDING }}</p>
    <p v-if="error" class="error banner">{{ error }}</p>
    <div class="card highlight">
      <p class="hi">Hi {{ player }},</p>
      <template v-if="nextMatch">
        <p v-if="isKnownMat(nextMatch.mat)" class="big">
          You are expected at <strong>mat {{ nextMatch.mat }}</strong>
        </p>
        <p v-else class="big">{{ FINAL_MAT_PENDING }}</p>
        <p class="time">at <strong>{{ fmtTime(nextMatch) }}</strong></p>
        <p v-if="nextMatch.poule" class="vs">Poule {{ nextMatch.poule }}</p>
        <VenueMap
          v-if="showMap && isKnownMat(nextMatch.mat)"
          :highlight-mat="nextMatch.mat"
          class="map-preview"
        />
      </template>
      <p v-else-if="myMatches.length">All your matches have passed. Good job today!</p>
      <p v-else-if="!error">No matches scheduled for you yet.</p>
      <div class="btn-row card-actions">
        <button
          v-if="nextMatch && isKnownMat(nextMatch.mat)"
          class="btn-subtle"
          :class="{ active: showMap }"
          @click="toggleMap"
        >
          {{ showMap ? 'Hide map' : 'Show map' }}
        </button>
        <button class="ghost" @click="logout">Not you? Switch player</button>
      </div>
    </div>

    <div v-if="myMatches.length" class="card">
      <button class="mini-toggle" @click="toggleHidePassed">
        {{ hidePassed ? 'Toon gespeelde wedstrijden' : 'Verberg gespeelde wedstrijden' }}
      </button>
      <h2>Your matches</h2>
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
