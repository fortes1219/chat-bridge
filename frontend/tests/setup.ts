import { beforeEach, vi } from 'vitest';
import { getSampleQuestionsMock, SAMPLE_QUESTIONS } from './helpers/samples';
import { FIRST_BUILD, getPageBuildMock } from './helpers/page';

// Before the first question the chat asks the service for its sample questions. In the tests they
// come from a stand-in, the sample news' questions unless a test says otherwise.
vi.mock('@/service/api/samples', () => ({
  getSampleQuestions: () => getSampleQuestionsMock()
}));

// The chat asks which build the service serves, to tell when the page is older than the service.
vi.mock('@/service/api/page', () => ({
  getPageBuild: () => getPageBuildMock()
}));

beforeEach(() => {
  getSampleQuestionsMock.mockReset().mockResolvedValue(SAMPLE_QUESTIONS);
  getPageBuildMock.mockReset().mockResolvedValue(FIRST_BUILD);
});

// Every view that shows the strategy opens the page's one real-time connection. In the tests it is
// made by a stand-in manager, so nothing reaches the network and a test can send it events.
vi.mock('@/service/socket/manager', async importOriginal => {
  const actual = await importOriginal<typeof import('@/service/socket/manager')>();
  const { standInManager } = await import('./helpers/socket');
  const hub = actual.createSocketHub({ createManager: standInManager, origin: 'http://127.0.0.1:8000' });
  return { ...actual, getSocketHub: () => hub };
});
