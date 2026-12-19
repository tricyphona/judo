// Tiny path-based router (no dependency): / = player, /admin = admin, /manager = manager.
import { ref } from 'vue'

export const path = ref(window.location.pathname)

export function navigate(to) {
  history.pushState({}, '', to)
  path.value = to
}

function onPopState() {
  path.value = window.location.pathname
}

export function startRouter() {
  window.addEventListener('popstate', onPopState)
}

export function stopRouter() {
  window.removeEventListener('popstate', onPopState)
}
