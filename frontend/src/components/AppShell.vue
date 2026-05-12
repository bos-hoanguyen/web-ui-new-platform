<script setup lang="ts">
import { computed, ref } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import { useSearchStore } from '../stores/search';
import { useSessionStore } from '../stores/session';
import { useThemeStore } from '../stores/theme';
import bosLogo from '../BOS_Logo_4E_RGB.avif';

const route = useRoute();
const router = useRouter();
const session = useSessionStore();
const theme = useThemeStore();
const search = useSearchStore();
const navItems = [
  { label: 'Home', to: '/' },
  { label: 'Configuration', to: '/configuration' },
  { label: 'Run Monitor', to: '/monitor' },
];
const activePath = computed(() => route.path);

const searchInput = ref(search.query);

function submitSearch() {
  const q = searchInput.value.trim();
  if (!q) return;
  search.setQuery(q);
  router.push({ path: '/', query: { q } });
}

function clearSearch() {
  searchInput.value = '';
  search.clear();
  if (route.query.q) {
    router.push({ path: route.path, query: { ...route.query, q: undefined } });
  }
}

async function logout() {
  await session.logout();
  router.push('/login');
}
</script>

<template>
  <div class="app-shell">
    <div class="ambient ambient-a" aria-hidden="true" />
    <div class="ambient ambient-b" aria-hidden="true" />
    <header class="topbar">
      <RouterLink class="brand" to="/" aria-label="Go home">
        <img class="brand-logo-image" :src="bosLogo" alt="BOS Semiconductor" />
        <span>
          <strong>SQA Automation</strong>
          <small>Dashboard Intelligence Platform</small>
        </span>
      </RouterLink>

      <nav class="nav-pills" aria-label="Primary navigation">
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to" :class="{ active: activePath === item.to || (item.to !== '/' && activePath.startsWith(item.to)) }">
          {{ item.label }}
        </RouterLink>
      </nav>

      <label class="global-search">
        <span aria-hidden="true">⌕</span>
        <input
          v-model="searchInput"
          placeholder="Search run ID, test case, board, host, owner, Codebeamer item…"
          aria-label="Global search"
          type="search"
          @keyup.enter="submitSearch"
        />
        <button
          v-if="searchInput"
          type="button"
          class="search-clear"
          aria-label="Clear search"
          @click="clearSearch"
        >×</button>
      </label>

      <button class="theme-toggle" type="button" :aria-label="`Switch to ${theme.mode === 'dark' ? 'light' : 'dark'} mode`" @click="theme.toggleMode()">
        {{ theme.mode === 'dark' ? 'Light' : 'Dark' }}
      </button>

      <RouterLink v-if="session.user" class="user-chip" to="/account">
        <span class="avatar">{{ session.user.avatar }}</span>
        <span><b>{{ session.user.name }}</b><small>{{ session.user.title }}</small></span>
      </RouterLink>
      <button v-if="session.user" class="logout-button" type="button" @click="logout">Logout</button>
      <RouterLink v-else class="login-button" to="/login">Login</RouterLink>
    </header>

    <main class="shell-content">
      <slot />
    </main>
  </div>
</template>
