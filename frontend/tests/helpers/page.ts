import { vi } from 'vitest';
import type { PageBuild } from '@/service/api/page';

/** The build the stand-in service serves; tests change it to stand for an update. */
export const FIRST_BUILD = 'build-1';

export const getPageBuildMock = vi.fn<() => Promise<PageBuild>>();
