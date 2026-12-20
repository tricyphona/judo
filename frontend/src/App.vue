<script setup>
// App shell: header + route switch between the three parts.
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { path, startRouter, stopRouter } from './router'
import PlayerView from './views/PlayerView.vue'
import AdminView from './views/AdminView.vue'
import ManagerView from './views/ManagerView.vue'
import UserAdminView from './views/UserAdminView.vue'
import PasswordView from './views/PasswordView.vue'
import ManagerPasswordView from './views/ManagerPasswordView.vue'
import CreateUserView from './views/CreateUserView.vue'

const view = computed(() => {
  if (path.value.startsWith('/admin/users/new')) return CreateUserView
  if (path.value.startsWith('/admin/users')) return UserAdminView
  if (path.value.startsWith('/admin/password')) return PasswordView
  if (path.value.startsWith('/admin')) return AdminView
  if (path.value.startsWith('/manager/password')) return ManagerPasswordView
  if (path.value.startsWith('/manager')) return ManagerView
  return PlayerView
})

onMounted(startRouter)
onBeforeUnmount(stopRouter)
</script>

<template>
  <main class="page">
    <header class="header">
      <h1>Tatami Schedule</h1>
      <p class="sub">Judo tournament — find your mat and start time</p>
    </header>
    <component :is="view" />
  </main>
</template>
