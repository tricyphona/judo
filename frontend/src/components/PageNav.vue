<script setup>
// Fixed navigation row shown at the top of every subpage: back on the left,
// optional account actions and log out on the right.
import { navigate } from '../router'
import { t } from '../i18n'

defineProps({
  backTo: { type: String, default: '/' },
  backLabel: { type: String, default: '' },
  logout: { type: Function, default: null },
})
</script>

<template>
  <div class="page-nav">
    <button class="btn-back" @click="navigate(backTo)">← {{ backLabel || t('nav.backPlayers') }}</button>
    <div class="page-nav-actions">
      <slot name="actions" />
      <button v-if="logout" class="btn-back" @click="logout">{{ t('nav.logout') }}</button>
    </div>
  </div>
</template>
