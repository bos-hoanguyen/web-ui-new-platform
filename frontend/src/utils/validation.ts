import type { DeviceHost, ExecutionProfile, ValidationItem } from '../types/domain';

export function validateRunConfiguration(testCaseIds: string[], profile: ExecutionProfile, device: DeviceHost | null): ValidationItem[] {
  return [
    { label: 'Test cases selected', valid: testCaseIds.length > 0, message: 'Select at least one test case.' },
    { label: 'Execution profile valid', valid: Boolean(profile.command.trim()), message: 'Execution command is required.' },
    { label: 'Device selected', valid: Boolean(device), message: 'Select a device or host.' },
    { label: 'Device available', valid: Boolean(device && (device.status === 'Free' || device.status === 'Reserved')), message: 'Device must be free or reserved.' },
    { label: 'Artifact rules configured', valid: profile.artifact_rules.length > 0, message: 'At least one artifact rule is required.' },
  ];
}
