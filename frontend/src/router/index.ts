import { createRouter, createWebHistory } from 'vue-router';
import HomeView from '../views/HomeView.vue';
import ConfigurationView from '../views/ConfigurationView.vue';
import RunMonitorView from '../views/RunMonitorView.vue';
import AccountView from '../views/AccountView.vue';
import LoginView from '../views/LoginView.vue';
import { useSessionStore } from '../stores/session';

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { requiresAuth: true } },
    { path: '/configuration', name: 'configuration', component: ConfigurationView, meta: { requiresAuth: true } },
    { path: '/monitor/:runId?', name: 'monitor', component: RunMonitorView, meta: { requiresAuth: true } },
    { path: '/account', name: 'account', component: AccountView, meta: { requiresAuth: true } },
    { path: '/login', name: 'login', component: LoginView },
  ],
});

router.beforeEach(async (to) => {
  const session = useSessionStore();
  await session.bootstrap();
  if (to.meta.requiresAuth && !session.user) {
    return { path: '/login', query: { redirect: to.fullPath } };
  }
  if (to.path === '/login' && session.user) {
    return '/';
  }
  return true;
});
