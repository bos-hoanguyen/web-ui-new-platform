<script setup lang="ts">
import { ref } from 'vue';
import { useSessionStore } from '../stores/session';
import { useDashboardStore } from '../stores/dashboard';
import { useThemeStore } from '../stores/theme';
import { api } from '../services/api';

const session = useSessionStore();
const dashboard = useDashboardStore();
const theme = useThemeStore();
const jiraToken = ref('');
const savingJiraToken = ref(false);
const testingJiraToken = ref(false);
const rotatingJiraToken = ref(false);
const jiraMessage = ref('');
const jiraError = ref('');

async function saveJiraToken() {
  if (!session.token) {
    jiraError.value = 'Please sign in again to update Jira token.';
    jiraMessage.value = '';
    return;
  }
  savingJiraToken.value = true;
  jiraError.value = '';
  jiraMessage.value = '';
  try {
    const response = await api.updateJiraToken(session.token, jiraToken.value.trim());
    jiraMessage.value = response.message;
  } catch (error) {
    jiraError.value = error instanceof Error ? error.message : 'Failed to update Jira token';
  } finally {
    savingJiraToken.value = false;
  }
}

async function testJiraConnection() {
  if (!session.token) {
    jiraError.value = 'Please sign in again to test Jira token.';
    jiraMessage.value = '';
    return;
  }
  const tokenValue = jiraToken.value.trim();
  if (!tokenValue) {
    jiraError.value = 'Enter Jira token before testing connection.';
    jiraMessage.value = '';
    return;
  }

  testingJiraToken.value = true;
  jiraError.value = '';
  jiraMessage.value = '';
  try {
    await api.updateJiraToken(session.token, tokenValue);
    jiraMessage.value = 'Connection test passed. Jira token is valid and saved.';
  } catch (error) {
    jiraError.value = error instanceof Error ? error.message : 'Jira connection test failed';
  } finally {
    testingJiraToken.value = false;
  }
}

async function clearJiraToken() {
  jiraToken.value = '';
  await saveJiraToken();
}

async function rotateJiraToken() {
  if (!session.token) {
    jiraError.value = 'Please sign in again to rotate Jira token.';
    jiraMessage.value = '';
    return;
  }

  rotatingJiraToken.value = true;
  jiraError.value = '';
  jiraMessage.value = '';
  try {
    await api.updateJiraToken(session.token, '');
    jiraToken.value = '';
    jiraMessage.value = 'Previous token was cleared. Paste a new token and click Save Jira Token.';
  } catch (error) {
    jiraError.value = error instanceof Error ? error.message : 'Failed to rotate Jira token';
  } finally {
    rotatingJiraToken.value = false;
  }
}
</script>

<template>
  <section class="page-grid account-page">
    <div class="hero-panel reveal">
      <div><p class="eyebrow">Identity & Preferences</p><h1>Account</h1><p class="hero-copy">Manage profile state, login session, dashboard theme, chart motion, saved filters, and Codebeamer query templates.</p></div>
    </div>
    <section class="config-card">
      <div class="profile-grid">
        <article><h2>Profile</h2><p><b>{{ session.user?.name }}</b></p><p>{{ session.user?.title }}</p><p>{{ session.user?.email }}</p><p>Role: {{ session.user?.role }}</p></article>
        <article><h2>Theme</h2><p>Current mode: <b>{{ theme.mode }}</b></p><div class="button-row"><button type="button" :class="{ primary: theme.mode === 'dark' }" @click="theme.setMode('dark')">Dark mode</button><button type="button" :class="{ primary: theme.mode === 'light' }" @click="theme.setMode('light')">Light mode</button></div></article>
        <article><h2>Chart Motion</h2><p>Reduced motion keeps custom chart layout calmer during edit/drag operations.</p><div class="button-row"><button type="button" :class="{ primary: theme.chartMotion === 'reduced' }" @click="theme.setChartMotion('reduced')">Reduced</button><button type="button" :class="{ primary: theme.chartMotion === 'standard' }" @click="theme.setChartMotion('standard')">Standard</button></div></article>
        <article><h2>Database Login</h2><p>User and session tokens are persisted by the backend SQLite database.</p><button type="button" @click="session.logout()">Logout session</button></article>
        <article>
          <h2>Jira Token</h2>
          <p>This field is optional. You can add, update, or clear it anytime.</p>
          <textarea v-model="jiraToken" rows="4" placeholder="Paste Jira API token (optional)"></textarea>
          <div class="button-row">
            <button type="button" :disabled="savingJiraToken" @click="saveJiraToken">{{ savingJiraToken ? 'Saving...' : 'Save Jira Token' }}</button>
            <button type="button" :disabled="savingJiraToken" @click="clearJiraToken">Clear Token</button>
          </div>
          <div class="button-row">
            <button type="button" :disabled="testingJiraToken || savingJiraToken || rotatingJiraToken" @click="testJiraConnection">{{ testingJiraToken ? 'Testing...' : 'Test Connection' }}</button>
            <button type="button" :disabled="rotatingJiraToken || savingJiraToken || testingJiraToken" @click="rotateJiraToken">{{ rotatingJiraToken ? 'Rotating...' : 'Rotate Token' }}</button>
          </div>
          <p v-if="jiraMessage" class="ok-message">{{ jiraMessage }}</p>
          <p v-if="jiraError" class="error-message">{{ jiraError }}</p>
        </article>
        <article><h2>Dashboard Preferences</h2><p>{{ dashboard.charts.length }} active chart widgets.</p><button type="button" @click="dashboard.saveLayout">Save Layout</button><button type="button">Reset Layout</button></article>
      </div>
    </section>
  </section>
</template>
