<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const player = ref(localStorage.getItem('judo_player') || '')
const now = ref(new Date())
let clockTimer = null
let pollTimer = null
const nameInput = ref('')
const myMatches = ref([])
const error = ref('')
const loading = ref(false)
const hidePassed = ref(localStorage.getItem('judo_hide_passed') === '1')
async function backgroundRefresh() {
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
  const d = new Date(m.start_time)
  return d.getHours() * 60 + d.getMinutes()
}

function fmtTime(m) {
  return m.start_time.slice(11, 16)
}

const nowMinutes = computed(() => now.value.getHours() * 60 + now.value.getMinutes())

// 2 minuten buffer: een wedstrijd telt pas als 'gespeeld' ná starttijd + 2 min
const MATCH_BUFFER_MIN = 2
const isPassed = (m) => matchMinutes(m) < nowMinutes.value - MATCH_BUFFER_MIN

const nextMatch = computed(
  () => myMatches.value.find((m) => !isPassed(m)) || null,
)

const visibleMyMatches = computed(() =>
  hidePassed.value ? myMatches.value.filter((m) => !isPassed(m)) : myMatches.value,
)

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
      <p v-if="error" class="error banner">{{ error }}</p>
      <div class="card highlight">
        <p class="hi">Hi {{ player }},</p>
        <template v-if="nextMatch">
          <p class="big">You are expected at <strong>mat {{ nextMatch.mat }}</strong></p>
          <p class="time">at <strong>{{ fmtTime(nextMatch) }}</strong></p>
        </template>
        <p v-else-if="myMatches.length">All your matches have passed. Good job today!</p>
        <p v-else-if="!error">No matches scheduled for you yet.</p>
        <button class="ghost" @click="logout">Not you? Switch player</button>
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
            <span class="mat">Mat {{ m.mat }}</span>
            <span class="when">{{ fmtTime(m) }}</span>
          </li>
        </ul>
      </div>

    </section>
  </main>
</template>
