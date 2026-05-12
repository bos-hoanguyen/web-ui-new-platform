<script setup lang="ts">
import { ref } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import { api } from '../services/api';
import { useSessionStore } from '../stores/session';
import bosLogo from '../BOS_Logo_4E_RGB.avif';

type AuthMode = 'login' | 'register' | 'forgot';
const LAST_LOGIN_IDENTIFIER_KEY = 'sqa_last_login_identifier';

function readLastLoginIdentifier(): string {
  if (typeof window === 'undefined') return '';
  return localStorage.getItem(LAST_LOGIN_IDENTIFIER_KEY) || '';
}

function saveLastLoginIdentifier(value: string): void {
  if (typeof window === 'undefined') return;
  const normalized = value.trim();
  if (!normalized) return;
  localStorage.setItem(LAST_LOGIN_IDENTIFIER_KEY, normalized);
}

function clearLastLoginIdentifier(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem(LAST_LOGIN_IDENTIFIER_KEY);
}

const route = useRoute();
const router = useRouter();
const session = useSessionStore();
const mode = ref<AuthMode>('login');
const username = ref(readLastLoginIdentifier());
const password = ref('');
const rememberMe = ref(false);
const registerName = ref('');
const registerUsername = ref('');
const registerEmail = ref('');
const registerPassword = ref('');
const confirmPassword = ref('');
const forgotIdentifier = ref('');
const authMessage = ref<string | null>(null);
const authError = ref<string | null>(null);
const submitting = ref(false);

function setMode(nextMode: AuthMode, keepMessage = false) {
  mode.value = nextMode;
  session.error = null;
  if (!keepMessage) authMessage.value = null;
  authError.value = null;
}

async function submitLogin() {
  await session.login(username.value, password.value);
  if (rememberMe.value) {
    saveLastLoginIdentifier(username.value);
  } else {
    clearLastLoginIdentifier();
  }
  router.push(typeof route.query.redirect === 'string' ? route.query.redirect : '/');
}

async function submitRegister() {
  if (registerPassword.value !== confirmPassword.value) {
    authError.value = 'Passwords do not match.';
    return;
  }

  const response = await api.register({
    username: registerUsername.value,
    name: registerName.value,
    email: registerEmail.value,
    password: registerPassword.value,
  });

  authMessage.value = `${response.message}. Please sign in with your new account.`;
  username.value = registerUsername.value;
  saveLastLoginIdentifier(registerUsername.value);
  password.value = '';
  registerPassword.value = '';
  confirmPassword.value = '';
  setMode('login', true);
}

async function submitForgotPassword() {
  const response = await api.forgotPassword(forgotIdentifier.value);
  authMessage.value = response.temporary_password
    ? `Temporary password: ${response.temporary_password}`
    : response.message;
  username.value = forgotIdentifier.value;
  saveLastLoginIdentifier(forgotIdentifier.value);
  password.value = '';
  setMode('login', true);
}

async function submit() {
  submitting.value = true;
  session.error = null;
  authError.value = null;
  authMessage.value = null;
  try {
    if (mode.value === 'login') {
      await submitLogin();
      return;
    }
    if (mode.value === 'register') {
      await submitRegister();
      return;
    }
    await submitForgotPassword();
  } catch (error) {
    authError.value = error instanceof Error ? error.message : 'Authentication request failed';
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <section class="login-view">
    <form class="login-card" @submit.prevent="submit">
      <RouterLink class="brand-corner" to="/" aria-label="Go home">
        <img class="brand-corner-logo" :src="bosLogo" alt="BOS Semiconductor" />
      </RouterLink>

      <!-- Login Form -->
      <template v-if="mode === 'login'">
        <h1>Sign In</h1>
        <p class="subtitle">Welcome back to SQA Dashboard</p>

        <div v-if="authMessage" class="success-message">{{ authMessage }}</div>
        <div v-if="authError || session.error" class="error-message">{{ authError ?? session.error }}</div>

        <label>
          USERNAME OR EMAIL
          <input v-model="username" type="text" autocomplete="username" placeholder="Enter your username or email" />
        </label>

        <label>
          PASSWORD
          <input v-model="password" type="password" autocomplete="current-password" placeholder="Enter your password" />
        </label>

        <div class="checkbox-row">
          <div class="checkbox-wrapper">
            <input v-model="rememberMe" type="checkbox" id="remember-me" />
            <label for="remember-me">Remember Me</label>
          </div>
          <button type="button" class="auth-link subtle-link" @click="setMode('forgot')">Forgot Password?</button>
        </div>

        <button class="auth-button" type="submit" :disabled="session.loading || submitting">
          {{ session.loading || submitting ? 'Signing in...' : 'Sign In' }}
        </button>

        <div class="footer-text">
          Not a member? <button type="button" class="auth-link" @click="setMode('register')">Sign Up</button>
        </div>
      </template>

      <!-- Register Form -->
      <template v-else-if="mode === 'register'">
        <h1>Sign Up</h1>
        <p class="subtitle">Create a new account to get started</p>

        <div v-if="authMessage" class="success-message">{{ authMessage }}</div>
        <div v-if="authError || session.error" class="error-message">{{ authError ?? session.error }}</div>

        <label>
          FULL NAME
          <input v-model="registerName" type="text" autocomplete="name" placeholder="Enter your full name" />
        </label>

        <label>
          USERNAME
          <input v-model="registerUsername" type="text" autocomplete="username" placeholder="Choose a username" />
        </label>

        <label>
          EMAIL
          <input v-model="registerEmail" type="email" autocomplete="email" placeholder="Enter your email address" />
        </label>

        <label>
          PASSWORD
          <input v-model="registerPassword" type="password" autocomplete="new-password" placeholder="Create a password" />
        </label>

        <label>
          CONFIRM PASSWORD
          <input v-model="confirmPassword" type="password" autocomplete="new-password" placeholder="Confirm your password" />
        </label>

        <button class="auth-button" type="submit" :disabled="submitting">
          {{ submitting ? 'Creating account...' : 'Sign Up' }}
        </button>

        <div class="footer-text">
          Already a member? <button type="button" class="auth-link" @click="setMode('login')">Sign In</button>
        </div>
      </template>

      <!-- Forgot Password Form -->
      <template v-else>
        <h1>Forgot Password</h1>
        <p class="subtitle">Enter your email to receive a reset link</p>

        <div v-if="authMessage" class="success-message">{{ authMessage }}</div>
        <div v-if="authError || session.error" class="error-message">{{ authError ?? session.error }}</div>

        <label>
          EMAIL
          <input v-model="forgotIdentifier" type="email" autocomplete="email" placeholder="Enter your email address" />
        </label>

        <button class="auth-button" type="submit" :disabled="submitting">
          {{ submitting ? 'Sending...' : 'Send Reset Link' }}
        </button>

        <div class="footer-text">
          Remember your password? <button type="button" class="auth-link" @click="setMode('login')">Sign In</button>
        </div>
      </template>
    </form>
  </section>
</template>
