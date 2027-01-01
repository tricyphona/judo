<script setup>
// Venue floor plan (schematic, not to scale) based on the hand-drawn layout:
// mats 1-4 front row (6x6), mats 5-9 back row in snake numbering (6x5),
// warm-up strip on the right, podium bottom-right, entrance bottom-left.
// Mat geometry lives in this array so highlighting/positions are data-driven.
import { computed } from 'vue'
import { t } from '../i18n'

const props = defineProps({
  // Mat number (player page) or array of mat numbers (manager page) to highlight.
  highlightMat: { type: [Number, Array], default: 0 },
  // When true, mats are clickable and emit 'mat-click' with the mat number.
  selectable: { type: Boolean, default: false },
})

const emit = defineEmits(['mat-click'])

const highlighted = computed(() => {
  const v = props.highlightMat
  return new Set(Array.isArray(v) ? v : [v].filter(Boolean))
})

const mats = [
  // Front row, left to right: 1, 2, 3, 4 (6x6), wide gaps for walking space
  { n: 1, x: 2, y: 12, w: 6, h: 6 },
  { n: 2, x: 12, y: 12, w: 6, h: 6 },
  { n: 3, x: 22, y: 12, w: 6, h: 6 },
  { n: 4, x: 32, y: 12, w: 6, h: 6 },
  // Back row, snake numbering: 5 is back-right, 9 is back-left (6x5)
  { n: 5, x: 32, y: 3, w: 6, h: 5 },
  { n: 6, x: 24.5, y: 3, w: 6, h: 5 },
  { n: 7, x: 17, y: 3, w: 6, h: 5 },
  { n: 8, x: 9.5, y: 3, w: 6, h: 5 },
  { n: 9, x: 2, y: 3, w: 6, h: 5 },
]
</script>

<template>
  <svg class="venue-map" viewBox="0 0 48 26" role="img" :aria-label="t('map.label')">
    <defs>
      <marker
        id="arrow" viewBox="0 0 10 10" refX="9" refY="5"
        markerWidth="2.4" markerHeight="2.4" markerUnits="userSpaceOnUse"
        orient="auto-start-reverse"
      >
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#f87171" class="map-arrow-head" />
      </marker>
    </defs>

    <!-- Hall outline -->
    <rect x="1" y="1" width="46" height="22" class="map-hall" />

    <!-- Warm-up area on the right: plain rectangle again -->
    <rect x="41" y="3" width="6" height="16" class="map-area" />
    <text transform="translate(44.6 11) rotate(-90)" text-anchor="middle" class="map-label">{{ t('map.warmup') }}</text>

    <!-- Podium, bottom-right, directly below the warm-up area -->
    <rect x="41" y="19.5" width="6" height="3" class="map-area" />
    <text x="44" y="21.4" text-anchor="middle" class="map-label small">{{ t('map.podium') }}</text>

    <!-- Competition mats -->
    <g v-for="m in mats" :key="m.n">
      <rect
        :x="m.x" :y="m.y" :width="m.w" :height="m.h"
        class="map-mat"
        :class="{ 'mat-highlight': highlighted.has(m.n), 'mat-clickable': selectable }"
        @click="selectable && emit('mat-click', m.n)"
      />
      <text
        :x="m.x + m.w / 2" :y="m.y + m.h / 2"
        text-anchor="middle" dominant-baseline="central"
        class="map-mat-number"
        :class="{ 'mat-highlight-text': highlighted.has(m.n) }"
      >{{ m.n }}</text>
    </g>

    <!-- Entrance, bottom-left, with arrow pointing into the hall -->
    <line x1="4" y1="25.4" x2="4" y2="20" stroke="#f87171" stroke-width="0.35" class="map-arrow" marker-end="url(#arrow)" />
    <text x="5.5" y="25.2" class="map-label">{{ t('map.entrance') }}</text>
  </svg>
</template>
