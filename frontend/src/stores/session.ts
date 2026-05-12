import { defineStore } from 'pinia';
import { api } from '../services/api';
import type { User } from '../types/domain';

interface SessionState {
  token: string | null;
  user: User | null;
  loading: boolean;
  error: string | null;
  initialized: boolean;
}

export const useSessionStore = defineStore('session', {
  state: (): SessionState => ({
    token: localStorage.getItem('sqa_token'),
    user: null,
    loading: false,
    error: null,
    initialized: false,
  }),
  actions: {
    async bootstrap() {
      if (this.initialized) return;

      const effectiveToken = this.token ?? 'cookie-session';
      try {
        this.user = await api.me(effectiveToken);
        this.token = effectiveToken;
        if (effectiveToken !== 'cookie-session') {
          localStorage.setItem('sqa_token', effectiveToken);
        }
      } catch {
        this.token = null;
        this.user = null;
        localStorage.removeItem('sqa_token');
      } finally {
        this.initialized = true;
      }
    },
    async login(username: string, password: string) {
      this.loading = true;
      this.error = null;
      try {
        const response = await api.login(username, password);
        this.token = response.token;
        this.user = response.user;
        this.initialized = true;
        localStorage.setItem('sqa_token', response.token);
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Login failed';
        throw error;
      } finally {
        this.loading = false;
      }
    },
    async logout() {
      if (this.token) {
        await api.logout(this.token).catch(() => undefined);
      }
      this.token = null;
      this.user = null;
      localStorage.removeItem('sqa_token');
    },
  },
});
