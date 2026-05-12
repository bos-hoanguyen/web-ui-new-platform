import { mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import DeviceSelectionStep from '../DeviceSelectionStep.vue';
import { api } from '../../services/api';
import type { DeviceHost } from '../../types/domain';

vi.mock('../../services/api', () => ({
  api: {
    getBoardDetail: vi.fn(),
  },
}));

const formSectionStub = {
  template: '<section><slot /></section>',
};

const statusBadgeStub = {
  props: ['status'],
  template: '<span>{{ status }}</span>',
};

const devices: DeviceHost[] = [
  {
    system: 'Powertrain Rig',
    board: 'BOARD-01',
    status: 'Free',
    host: 'host-01',
    owner: 'Lab Team',
    last_used: '2m ago',
    capabilities: ['CAN', 'UART'],
  },
  {
    board: 'BOARD-02',
    status: 'Reserved',
    host: 'host-02',
    owner: '',
    last_used: '',
    capabilities: [],
  },
];

function mountStep(overrides: Record<string, unknown> = {}) {
  return mount(DeviceSelectionStep, {
    props: {
      devices,
      selectedDevice: null,
      loading: false,
      error: null,
      ...overrides,
    },
    global: {
      stubs: {
        FormSection: formSectionStub,
        StatusBadge: statusBadgeStub,
      },
    },
  });
}

describe('DeviceSelectionStep', () => {
  it('renders system details and missing-system fallback', () => {
    const wrapper = mountStep();
    const text = wrapper.text();

    expect(text).toContain('System: Powertrain Rig');
    expect(text).toContain('System: System not specified');
    expect(text).toContain('Board: BOARD-01');
    expect(text).toContain('Host: host-01');
    expect(text).toContain('Owner: Unassigned');
    expect(text).toContain('Last used: Unknown');
    expect(text).toContain('No capability metadata');
  });

  it('emits selected board/host when clicking an item', async () => {
    const wrapper = mountStep();
    const items = wrapper.findAll('.device-grid article');

    await items[0].trigger('click');

    const events = wrapper.emitted('select');
    expect(events).toBeTruthy();
    expect(events?.[0]?.[0]).toMatchObject({
      board: 'BOARD-01',
      host: 'host-01',
      system: 'Powertrain Rig',
    });
  });

  it('checks availability and keeps the existing availability message behavior', async () => {
    vi.mocked(api.getBoardDetail).mockResolvedValue({
      dynamic: { is_used: false, power_status: 'on' },
    } as Record<string, unknown>);

    const wrapper = mountStep({ selectedDevice: devices[0] });

    await wrapper.get('button').trigger('click');

    expect(api.getBoardDetail).toHaveBeenCalledWith('BOARD-01');
    expect(wrapper.text()).toContain('BOARD-01 is available (power: on).');
  });

  it('shows empty/loading/error states', () => {
    const loadingWrapper = mountStep({ loading: true, devices: [] });
    expect(loadingWrapper.text()).toContain('Loading board and host inventory...');

    const errorWrapper = mountStep({ loading: false, error: 'Inventory API unavailable', devices: [] });
    expect(errorWrapper.text()).toContain('Inventory API unavailable');

    const emptyWrapper = mountStep({ loading: false, error: null, devices: [] });
    expect(emptyWrapper.text()).toContain('No systems are currently available in the selected environment.');
  });
});
