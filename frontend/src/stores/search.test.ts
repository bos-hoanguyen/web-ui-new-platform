import { createPinia, setActivePinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import { useSearchStore } from './search';

describe('useSearchStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('has empty query initially', () => {
    const store = useSearchStore();
    expect(store.query).toBe('');
  });

  it('setQuery updates the query value', () => {
    const store = useSearchStore();
    store.setQuery('RUN-42');
    expect(store.query).toBe('RUN-42');
  });

  it('setQuery trims whitespace', () => {
    const store = useSearchStore();
    store.setQuery('  myboard  ');
    expect(store.query).toBe('myboard');
  });

  it('setQuery with empty string results in empty query', () => {
    const store = useSearchStore();
    store.setQuery('something');
    store.setQuery('');
    expect(store.query).toBe('');
  });

  it('setQuery with whitespace-only is a no-op (empty after trim)', () => {
    const store = useSearchStore();
    store.setQuery('RUN-1');
    store.setQuery('   ');
    expect(store.query).toBe('');
  });

  it('clear resets query to empty string', () => {
    const store = useSearchStore();
    store.setQuery('owner:alice');
    store.clear();
    expect(store.query).toBe('');
  });

  it('clear on already-empty store remains empty', () => {
    const store = useSearchStore();
    store.clear();
    expect(store.query).toBe('');
  });
});
