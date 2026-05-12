/**
 * Tests for global search bar behaviour in AppShell.
 * Uses a lightweight harness that mirrors the component's reactive logic
 * without mounting the full AppShell (which requires image assets, router guards, etc.).
 */
import { createPinia, setActivePinia } from 'pinia';
import { ref } from 'vue';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { useSearchStore } from '../../stores/search';

// Minimal router mock
function makeRouter(currentQuery: Record<string, string> = {}) {
  const pushSpy = vi.fn();
  const currentRoute = { path: '/', query: currentQuery };
  return { push: pushSpy, currentRoute };
}

// Replicate the component's search logic as a composable so we can unit-test it.
function makeSearchLogic(router: ReturnType<typeof makeRouter>) {
  const search = useSearchStore();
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
    if (router.currentRoute.query.q) {
      router.push({ path: router.currentRoute.path, query: { ...router.currentRoute.query, q: undefined } });
    }
  }

  return { search, searchInput, submitSearch, clearSearch };
}

describe('AppShell global search logic', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  describe('submit behaviour', () => {
    it('navigates to / with query on Enter', () => {
      const router = makeRouter();
      const { searchInput, submitSearch } = makeSearchLogic(router);

      searchInput.value = 'RUN-99';
      submitSearch();

      expect(router.push).toHaveBeenCalledOnce();
      expect(router.push).toHaveBeenCalledWith({ path: '/', query: { q: 'RUN-99' } });
    });

    it('updates store query on submit', () => {
      const router = makeRouter();
      const { search, searchInput, submitSearch } = makeSearchLogic(router);

      searchInput.value = 'board:STM32';
      submitSearch();

      expect(search.query).toBe('board:STM32');
    });

    it('trims whitespace before submitting', () => {
      const router = makeRouter();
      const { searchInput, submitSearch } = makeSearchLogic(router);

      searchInput.value = '  owner:alice  ';
      submitSearch();

      expect(router.push).toHaveBeenCalledWith({ path: '/', query: { q: 'owner:alice' } });
    });

    it('does not navigate when input is empty (no-op)', () => {
      const router = makeRouter();
      const { searchInput, submitSearch } = makeSearchLogic(router);

      searchInput.value = '';
      submitSearch();

      expect(router.push).not.toHaveBeenCalled();
    });

    it('does not navigate when input is whitespace-only (no-op)', () => {
      const router = makeRouter();
      const { searchInput, submitSearch } = makeSearchLogic(router);

      searchInput.value = '   ';
      submitSearch();

      expect(router.push).not.toHaveBeenCalled();
    });
  });

  describe('clear behaviour', () => {
    it('resets searchInput to empty on clear', () => {
      const router = makeRouter({ q: 'RUN-1' });
      const { searchInput, clearSearch } = makeSearchLogic(router);

      searchInput.value = 'RUN-1';
      clearSearch();

      expect(searchInput.value).toBe('');
    });

    it('resets store query on clear', () => {
      const router = makeRouter({ q: 'RUN-1' });
      const { search, searchInput, clearSearch } = makeSearchLogic(router);

      searchInput.value = 'RUN-1';
      search.setQuery('RUN-1');
      clearSearch();

      expect(search.query).toBe('');
    });

    it('navigates to remove q param when a q query exists', () => {
      const router = makeRouter({ q: 'RUN-1' });
      const { searchInput, clearSearch } = makeSearchLogic(router);

      searchInput.value = 'RUN-1';
      clearSearch();

      expect(router.push).toHaveBeenCalledOnce();
      const call = router.push.mock.calls[0][0] as { path: string; query: Record<string, unknown> };
      expect(call.path).toBe('/');
      expect(call.query.q).toBeUndefined();
    });

    it('does not navigate when no q param is present on clear', () => {
      const router = makeRouter({});
      const { searchInput, clearSearch } = makeSearchLogic(router);

      searchInput.value = 'something';
      clearSearch();

      expect(router.push).not.toHaveBeenCalled();
    });
  });

  describe('input binding', () => {
    it('searchInput initialises from store query', () => {
      const store = useSearchStore();
      store.setQuery('initial');

      const router = makeRouter();
      const { searchInput } = makeSearchLogic(router);

      expect(searchInput.value).toBe('initial');
    });
  });
});
