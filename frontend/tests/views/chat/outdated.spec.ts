import { afterEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, type VueWrapper } from '@vue/test-utils';
import type { ProgramState } from '@/service/api/programs';
import { mountView } from '../../helpers/mount';
import { FIRST_BUILD, getPageBuildMock } from '../../helpers/page';
import { latestSocket } from '../../helpers/socket';

// The strategy beside the chat reads a fixed strategy, so no test reaches the network for it.
vi.mock('@/service/api/strategy', async () => {
  const { STRATEGY } = await import('../../helpers/strategy');
  return { getStrategy: () => Promise.resolve(STRATEGY), decideProposal: () => Promise.resolve(STRATEGY) };
});

const CODEX_IN: ProgramState[] = [
  { program: 'claude-code', state: 'not logged in' },
  { program: 'codex', state: 'logged in' }
];
vi.mock('@/service/api/programs', () => ({
  getPrograms: () => Promise.resolve(CODEX_IN),
  getModels: () => Promise.resolve([])
}));

import ChatPage from '@/views/chat/ChatPage.vue';

let wrapper: VueWrapper | undefined;

afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
});

async function open(language: 'en' | 'zh-TW' = 'en'): Promise<VueWrapper> {
  wrapper = (await mountView(ChatPage, { path: `/?lang=${language}` })).wrapper;
  await flushPromises();
  latestSocket().receive('connect');
  await flushPromises();
  return wrapper;
}

/** The service goes away and comes back, as a restart does, now serving `build`. */
async function restartServing(build: string | null): Promise<void> {
  latestSocket().receive('disconnect');
  getPageBuildMock.mockResolvedValue(build);
  latestSocket().receive('connect');
  await flushPromises();
}

function banner(page: VueWrapper) {
  return page.find('[data-test="page-outdated"]');
}

describe('a page left open while the service is updated', () => {
  it('says so once the service comes back serving another build, with a way to reload', async () => {
    const page = await open();
    expect(banner(page).exists()).toBe(false);

    await restartServing('build-2');

    expect(banner(page).text()).toContain('This page is out of date');
    expect(banner(page).find('button').text()).toBe('Reload');
  });

  it('says so in Traditional Chinese on the Chinese page', async () => {
    const page = await open('zh-TW');

    await restartServing('build-2');

    expect(banner(page).text()).toContain('這個頁面是舊版');
    expect(banner(page).find('button').text()).toBe('重新載入');
  });

  it('says nothing when the service comes back serving the same build', async () => {
    const page = await open();

    await restartServing(FIRST_BUILD);

    expect(banner(page).exists()).toBe(false);
  });

  it('asks again only after the connection dropped, not on the first connection', async () => {
    await open();

    expect(getPageBuildMock).toHaveBeenCalledTimes(1);
  });

  it('says nothing when the service cannot tell its build', async () => {
    getPageBuildMock.mockResolvedValue(null);
    const page = await open();

    await restartServing(null);

    expect(banner(page).exists()).toBe(false);
  });

  it('keeps the chat usable: the page is never reloaded behind the person’s back', async () => {
    const page = await open();

    await restartServing('build-2');

    expect(page.find('textarea[data-test="question-box"]').exists()).toBe(true);
  });
});
