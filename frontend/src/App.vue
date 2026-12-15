<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const player = ref(localStorage.getItem('judo_player') || '')
const now = ref(new Date())
let clockTimer = null
let pollTimer = null
const nameInput = ref('')
const knownPlayers = ref([])
const myMatches = ref([])
const allMatches = ref([])
const error = ref('')
const loading = ref(false)
const showAll = ref(true)

async function loadPublicData({ silent = false } = {}) {
  try {
    const [p, m] = await Promise.all([
      fetch('/api/players').then((r) => r.json()),
      fetch('/api/matches').then((r) => r.json()),
    ])
    knownPlayers.value = p
    allMatches.value = m
    error.value = ''
  } catch {
    if (!silent) error.value = 'Could not load the schedule. Please try again in a minute.'
  }
}

async function backgroundRefresh() {
  await loadPublicData({ silent: true })
  await refreshMyMatches()
}

function onFocus() {
  backgroundRefresh()
}

async function refreshMyMatches() {
  if (!player.value) return
  try {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: player.value }),
    })
    if (res.ok) {
      const data = await res.json()
      myMatches.value = data.matches
    }
  } catch {
    // silent: next poll or reload will pick it up
  }
}

onMounted(async () => {
  clockTimer = setInterval(() => { now.value = new Date() }, 60_000)
  pollTimer = setInterval(backgroundRefresh, 30_000)
  window.addEventListener('focus', onFocus)
  await loadPublicData()
  if (player.value) await loadSchedule(player.value)
})

async function loadSchedule(name) {
  loading.value = true
  error.value = ''
  try {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    })
    if (res.status === 404) {
      error.value = `No player found named "${name}". Check the spelling.`
      return
    }
    if (!res.ok) throw new Error('login failed')
    const data = await res.json()
    player.value = data.player
    myMatches.value = data.matches
    localStorage.setItem('judo_player', data.player)
    await loadPublicData()
  } catch {
    error.value = 'Something went wrong. Please try again in a minute.'
  } finally {
    loading.value = false
  }
}

function login() {
  if (nameInput.value.trim()) loadSchedule(nameInput.value.trim())
}

function logout() {
  player.value = ''
  myMatches.value = []
  nameInput.value = ''
  localStorage.removeItem('judo_player')
}

onBeforeUnmount(() => {
  clearInterval(clockTimer)
  clearInterval(pollTimer)
  window.removeEventListener('focus', onFocus)
})

function matchMinutes(m) {
  const [h, min] = m.start_time.split(':').map(Number)
  return h * 60 + min
}

const nowMinutes = computed(() => now.value.getHours() * 60 + now.value.getMinutes())

const isPassed = (m) => matchMinutes(m) < nowMinutes.value

const nextMatch = computed(
  () => myMatches.value.find((m) => !isPassed(m)) || null,
)

function opponentOf(m) {
  if (!player.value) return ''
  return m.player1 === player.value ? m.player2 : m.player1
}
</script>

<template>
  <main class="page">
    <header class="header">
      <h1>Tatami Schedule</h1>
      <p class="sub">Judo tournament — find your mat and start time</p>
    </header>

    <!-- Login view -->
    <section v-if="!player" class="card login-card">
      <label for="name">Your name</label>
      <input
        id="name"
        v-model="nameInput"
        list="players"
        placeholder="e.g. Anna de Vries"
        @keyup.enter="login"
      />
      <datalist id="players">
        <option v-for="p in knownPlayers" :key="p" :value="p" />
      </datalist>
      <button :disabled="loading || !nameInput.trim()" @click="login">
        {{ loading ? 'Looking you up…' : 'Find my matches' }}
      </button>
      <p v-if="error" class="error">{{ error }}</p>
    </section>

    <!-- Personal schedule view -->
    <section v-else>
      <p v-if="error" class="error banner">{{ error }}</p>
      <div class="card highlight">
        <p class="hi">Hi {{ player }},</p>
        <template v-if="nextMatch">
          <p class="big">You are expected at <strong>mat {{ nextMatch.mat }}</strong></p>
          <p class="time">at <strong>{{ nextMatch.start_time }}</strong></p>
          <p class="vs">against {{ opponentOf(nextMatch) }}</p>
        </template>
        <p v-else-if="myMatches.length">All your matches have passed. Good job today!</p>
        <p v-else-if="!error">No matches scheduled for you yet.</p>
        <button class="ghost" @click="logout">Not you? Switch player</button>
      </div>

      <div v-if="myMatches.length" class="card">
        <h2>Your matches</h2>
        <ul class="match-list">
          <li
            v-for="m in myMatches"
            :key="m.id"
            :class="{ passed: isPassed(m), next: m === nextMatch }"
          >
            <span class="mat">Mat {{ m.mat }}</span>
            <span class="when">{{ m.start_time }}</span>
            <span class="opp">vs {{ opponentOf(m) }}</span>
          </li>
        </ul>
      </div>

      <div class="card">
        <button class="fold-toggle" @click="showAll = !showAll">
          <h2>All matches</h2>
          <span class="caret">{{ showAll ? '−' : '+' }}</span>
        </button>
        <ul v-show="showAll" class="match-list">
          <li v-for="m in allMatches" :key="m.id" :class="{ passed: isPassed(m) }">
            <span class="mat">Mat {{ m.mat }}</span>
            <span class="when">{{ m.start_time }}</span>
            <span class="opp">{{ m.player1 }} vs {{ m.player2 }}</span>
          </li>
        </ul>
      </div>
    </section>
  </main>
</template>
