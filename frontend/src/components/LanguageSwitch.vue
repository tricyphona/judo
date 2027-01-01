<script setup>
import { locale, setLocale, t } from '../i18n'
</script>

<template>
  <div class="language-switch" role="group" :aria-label="t('app.language')">
    <button
      type="button"
      :class="{ active: locale === 'nl' }"
      :aria-pressed="locale === 'nl'"
      @click="setLocale('nl')"
    >
      NL
    </button>
    <button
      type="button"
      :class="{ active: locale === 'en' }"
      :aria-pressed="locale === 'en'"
      @click="setLocale('en')"
    >
      EN
    </button>
  </div>
</template>
