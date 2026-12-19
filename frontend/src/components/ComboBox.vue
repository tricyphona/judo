<script setup>
// Searchable combobox: type to filter suggestions (substring, case-insensitive),
// pick one or keep your own text. Works the same on desktop and mobile browsers
// (unlike native datalist). Suggestions only appear while typing, capped at 8.
import { computed, ref } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: '' },
  inputId: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const open = ref(false)
const highlight = ref(-1)

const filtered = computed(() => {
  const q = props.modelValue.trim().toLowerCase()
  if (!q) return []
  return props.options.filter((o) => o.toLowerCase().includes(q)).slice(0, 8)
})

function onInput(e) {
  emit('update:modelValue', e.target.value)
  open.value = true
  highlight.value = -1
}

function onFocus() {
  if (props.modelValue.trim()) open.value = true
}

function select(option) {
  emit('update:modelValue', option)
  open.value = false
  highlight.value = -1
}

function onBlur() {
  // Delay so a tap/click on an option registers before the dropdown closes.
  setTimeout(() => { open.value = false }, 150)
}

function onKeydown(e) {
  if (!open.value || !filtered.value.length) return
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    highlight.value = (highlight.value + 1) % filtered.value.length
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    highlight.value = (highlight.value - 1 + filtered.value.length) % filtered.value.length
  } else if (e.key === 'Enter' && highlight.value >= 0) {
    e.preventDefault()
    select(filtered.value[highlight.value])
  } else if (e.key === 'Escape') {
    open.value = false
  }
}
</script>

<template>
  <div class="combo">
    <input
      :id="inputId"
      :value="modelValue"
      :placeholder="placeholder"
      autocomplete="off"
      @input="onInput"
      @focus="onFocus"
      @blur="onBlur"
      @keydown="onKeydown"
    />
    <ul v-if="open && filtered.length" class="combo-list" role="listbox">
      <li
        v-for="(option, i) in filtered"
        :key="option"
        class="combo-option"
        :class="{ active: i === highlight }"
        role="option"
        :aria-selected="i === highlight"
        @mousedown.prevent="select(option)"
        @mouseenter="highlight = i"
      >
        {{ option }}
      </li>
    </ul>
  </div>
</template>
