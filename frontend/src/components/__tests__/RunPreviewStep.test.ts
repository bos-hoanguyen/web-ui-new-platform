import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import RunPreviewStep from '../RunPreviewStep.vue';

const formSectionStub = {
  template: '<section><slot /></section>',
};

const validValidation = [
  { label: 'Has test cases', valid: true, message: 'ok' },
  { label: 'Has board', valid: true, message: 'ok' },
];

const invalidValidation = [
  { label: 'Has test cases', valid: false, message: 'missing test cases' },
];

function createWrapper(overrides: Record<string, unknown> = {}) {
  return mount(RunPreviewStep, {
    props: {
      selectedIds: ['TC-101', 'TC-202'],
      selectedTests: [
        { id: 'TC-101', name: 'Boot smoke' },
        { id: 'TC-202', name: 'Network smoke' },
      ],
      profile: {
        name: 'Smoke Profile',
        command: 'pytest -m smoke',
        environment: 'lab',
        retries: 1,
        timeout_minutes: 30,
        parallelism: 2,
        artifact_rules: ['console.log'],
      },
      device: {
        board: 'BOARD-A',
        status: 'Free',
        host: 'host-01',
        owner: 'Lab Team',
        last_used: '2026-05-12',
        capabilities: ['uart'],
      },
      ownerName: 'Hoa Nguyen',
      runName: 'Smoke-2cases',
      validation: validValidation,
      running: false,
      ...overrides,
    },
    global: {
      stubs: {
        FormSection: formSectionStub,
      },
    },
  });
}

describe('RunPreviewStep', () => {
  it('shows run button but keeps it disabled until validation passes', () => {
    const wrapper = createWrapper({ validation: invalidValidation });
    const button = wrapper.get('button.danger-run');

    expect(button.text()).toBe('Run Test');
    expect(button.attributes('disabled')).toBeDefined();
  });

  it('enables button and applies centered placement class when valid', () => {
    const wrapper = createWrapper();
    const button = wrapper.get('button.danger-run');
    const ctaContainer = wrapper.get('[data-testid="run-cta-container"]');

    expect(button.attributes('disabled')).toBeUndefined();
    expect(ctaContainer.classes()).toContain('run-cta-centered');
  });

  it('renders preview data including run name, board, host, owner, and selected testcase names', () => {
    const wrapper = createWrapper();
    const text = wrapper.text();

    expect(text).toContain('Test Run Name');
    expect(text).toContain('Smoke-2cases');
    expect(text).toContain('2 selected');
    expect(text).toContain('BOARD-A');
    expect(text).toContain('host-01');
    expect(text).toContain('Hoa Nguyen');
    expect(text).toContain('TC-101 - Boot smoke');
    expect(text).toContain('TC-202 - Network smoke');
  });

  it('emits run payload and shows submitted summary after click', async () => {
    const wrapper = createWrapper();

    await wrapper.get('button.danger-run').trigger('click');

    const events = wrapper.emitted('run');
    expect(events).toBeTruthy();
    expect(events?.[0]?.[0]).toEqual({
      runName: 'Smoke-2cases',
      testCount: 2,
      tests: [
        { id: 'TC-101', name: 'Boot smoke' },
        { id: 'TC-202', name: 'Network smoke' },
      ],
      board: 'BOARD-A',
      host: 'host-01',
      owner: 'Hoa Nguyen',
    });

    const result = wrapper.get('[data-testid="run-result"]');
    expect(result.text()).toContain('Run Submitted');
    expect(result.text()).toContain('Smoke-2cases');
    expect(result.text()).toContain('Number of Tests: 2');
    expect(result.text()).toContain('Owner: Hoa Nguyen');
  });
});
