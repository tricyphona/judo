<script setup>
// Fixed navigation row shown at the top of every subpage: back on the left,
// log out on the right (only when a logout handler is provided).
import { navigate } from '../router'

defineProps({
  backTo: { type: String, default: '/' },
  backLabel: { type: String, default: 'Back to player page' },
  logout: { type: Function, default: null },
})
</script>

<template>
  <div class="page-nav">
    <button class="btn-back" @click="navigate(backTo)">← {{ backLabel }}</button>
    <button v-if="logout" class="btn-back" @click="logout">Log out</button>
  </div>
</template>
