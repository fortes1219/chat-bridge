import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, type VueWrapper } from '@vue/test-utils';
import type { Router } from 'vue-router';
import { CanceledError } from 'axios';
import type { ProgramModels, ProgramState } from '@/service/api/programs';
import type { ChatEvent, ChatRequest } from '@/service/api/chat';
import { CONTEXT_EVENT, PRICES, completedEvent, textEvent } from '../../helpers/sse';
import { mountView } from '../../helpers/mount';
import { getSampleQuestionsMock } from '../../helpers/samples';

const getProgramsMock = vi.fn<() => Promise<ProgramState[]>>();
const getModelsMock = vi.fn<() => Promise<ProgramModels[]>>();
// The strategy beside the chat reads a fixed strategy, so no test reaches the network for it.
vi.mock('@/service/api/strategy', async () => {
  const { STRATEGY } = await import('../../helpers/strategy');
  return { getStrategy: () => Promise.resolve(STRATEGY), decideProposal: () => Promise.resolve(STRATEGY) };
});

vi.mock('@/service/api/programs', () => ({
  getPrograms: () => getProgramsMock(),
  getModels: () => getModelsMock()
}));

const askMock = vi.fn<(input: ChatRequest, signal?: AbortSignal) => AsyncGenerator<ChatEvent, void, undefined>>();
vi.mock('@/service/api/chat', () => ({
  ask: (input: ChatRequest, signal?: AbortSignal) => askMock(input, signal)
}));

import ChatPage from '@/views/chat/ChatPage.vue';
import EffortPicker from '@/views/chat/components/EffortPicker.vue';
import ModelPicker from '@/views/chat/components/ModelPicker.vue';

// Claude Code's list starts with a named model, not Codex's `default`.
const CLAUDE_MODELS = [
  { id: 'opus', name: 'Opus' },
  { id: 'sonnet', name: 'Sonnet' }
];
const CODEX_MODELS = [
  { id: 'default', name: 'Default' },
  { id: 'gpt-a', name: 'GPT-A' }
];
const MODEL_LISTS: ProgramModels[] = [
  { program: 'claude-code', models: CLAUDE_MODELS },
  { program: 'codex', models: CODEX_MODELS }
];
const CODEX_ONLY: ProgramState[] = [
  { program: 'claude-code', state: 'not logged in' },
  { program: 'codex', state: 'logged in' }
];
const BOTH: ProgramState[] = [
  { program: 'claude-code', state: 'logged in' },
  { program: 'codex', state: 'logged in' }
];

/** An answer the test feeds one event at a time; `stop` ends it as a stop by the user would. */
function controlledAnswer() {
  const queue: ChatEvent[] = [];
  let wake: () => void = () => {};
  let ended = false;
  let failure: unknown;
  async function* events(_input: ChatRequest, signal?: AbortSignal): AsyncGenerator<ChatEvent, void, undefined> {
    signal?.addEventListener('abort', () => {
      failure = new CanceledError('canceled');
      wake();
    });
    while (true) {
      if (failure) throw failure;
      const next = queue.shift();
      if (next) {
        yield next;
        continue;
      }
      if (ended) return;
      await new Promise<void>(resolve => (wake = resolve));
    }
  }
  return {
    events,
    send(event: ChatEvent) {
      queue.push(event);
      wake();
    },
    fail(error: unknown) {
      failure = error;
      wake();
    },
    end() {
      ended = true;
      wake();
    }
  };
}

let wrapper: VueWrapper | undefined;
let router: Router;

beforeEach(() => {
  getProgramsMock.mockReset();
  getModelsMock.mockReset();
  getModelsMock.mockResolvedValue(MODEL_LISTS);
  askMock.mockReset();
});

afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
});

async function open(states: ProgramState[], path = '/?lang=en'): Promise<VueWrapper> {
  getProgramsMock.mockResolvedValue(states);
  ({ wrapper, router } = await mountView(ChatPage, { path }));
  await flushPromises();
  return wrapper;
}

async function typeAndSend(page: VueWrapper, question: string): Promise<void> {
  // The prompt puts the attribute on its textarea; the textarea's form sends the question.
  await page.find('textarea[data-test="question-box"]').setValue(question);
  await page.find('form').trigger('submit');
  await flushPromises();
}

describe('asking a question', () => {
  it('shows the sample questions the service offers; picking one fills the box and sends nothing', async () => {
    const page = await open(CODEX_ONLY);

    await page.find('[data-test="sample-0"]').trigger('click');

    const box = page.find('textarea[data-test="question-box"]').element as HTMLTextAreaElement;
    expect(box.value).toBe('Which of the Fed’s moves over the past half year shook the stock market?');
    expect(askMock).not.toHaveBeenCalled();
  });

  it('shows no sample question when the service offers none, and the box invites questions on the documents', async () => {
    getSampleQuestionsMock.mockResolvedValue([]);

    const page = await open(CODEX_ONLY);

    expect(page.find('[data-test="sample-questions"]').exists()).toBe(false);
    expect(page.find('[data-test="question-box"]').attributes('placeholder')).toBe(
      'Ask about the documents in the knowledge base…'
    );
  });

  it('shows the sample questions and the hint in Traditional Chinese on the Chinese page', async () => {
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');

    expect(page.find('[data-test="sample-0"]').text()).toBe('聯準會在這近半年的動向哪些行為導致股市動盪？');
    expect(page.find('[data-test="question-box"]').attributes('placeholder')).toBe('問問知識庫裡的文件……');
  });

  it('does not send an empty question or one longer than the service takes, and says why', async () => {
    const page = await open(CODEX_ONLY);

    await page.find('textarea[data-test="question-box"]').setValue('   ');
    await page.find('textarea[data-test="question-box"]').trigger('keydown', { key: 'Enter' });
    expect(page.find('[data-test="not-sent"]').text()).toBe('Type a question first.');
    await page.find('[data-test="send-or-stop"]').trigger('click');
    expect(page.find('[data-test="not-sent"]').text()).toBe('Type a question first.');

    await typeAndSend(page, 'x'.repeat(10_241));
    expect(page.find('[data-test="not-sent"]').text()).toBe('A question can be at most 10,240 characters.');

    expect(askMock).not.toHaveBeenCalled();
    expect(page.find('[data-test="sample-questions"]').exists()).toBe(true);
  });

  it('sends a question on Enter without saying it was empty', async () => {
    askMock.mockImplementation(controlledAnswer().events);
    const page = await open(CODEX_ONLY);
    const box = page.find('textarea[data-test="question-box"]');

    await box.setValue('Fed?');
    await box.trigger('keydown', { key: 'Enter' });
    await flushPromises();

    expect(askMock).toHaveBeenCalledWith(
      { question: 'Fed?', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );
    expect(page.find('[data-test="not-sent"]').exists()).toBe(false);
  });

  it('says it is working from sending until the first words, in the page’s language', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');

    await typeAndSend(page, '聯準會降息了嗎？');
    expect(page.find('[data-test="searching"]').text()).toBe('正在查新聞資料……');

    answer.send(CONTEXT_EVENT);
    await flushPromises();
    expect(page.find('[data-test="searching"]').exists()).toBe(false);
    expect(page.find('[data-test="waiting"]').text()).toBe('正在等 Codex 回答……');

    answer.send(textEvent('聯準會'));
    await flushPromises();
    expect(page.find('[data-test="waiting"]').exists()).toBe(false);
    answer.end();
  });

  it('names each language by its own name only in the language switch', async () => {
    const page = await open(CODEX_ONLY, '/?lang=en');

    const items = page.findComponent({ name: 'Select' }).props('items') as { label: string }[];
    expect(items.map(item => item.label)).toEqual(['繁體中文', 'English']);
    expect(page.find('[data-test="language"]').text()).toBe('English');
  });

  it('shows how many sources were found first, then the answer as it grows, the sources it cites and the notice', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY);

    await typeAndSend(page, 'Fed?');
    expect(askMock).toHaveBeenCalledWith(
      { question: 'Fed?', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );

    answer.send(CONTEXT_EVENT);
    await flushPromises();
    expect(page.find('[data-test="all-sources-toggle"]').text()).toBe('Found 2 sources');
    expect(page.find('[data-test="source-1"]').exists()).toBe(false);
    await page.find('[data-test="all-sources-toggle"]').trigger('click');
    await flushPromises();
    // A section name the sample news fixes is shown in the page's language; any other heading as written.
    expect(page.find('[data-test="source-1"]').text()).toBe(
      '[1] data/truth/a.md · Evidence of market impact · 2026-09-17'
    );
    expect(page.find('[data-test="source-2"]').text()).toBe('[2] data/truth/b.md · My own heading · No date');
    expect(page.find('[data-test="latest-date"]').text()).toBe('The data reaches 2026-09-17.');
    expect(page.find('[data-test="split-failed"]').exists()).toBe(false);
    expect(page.find('[data-test="notice"]').text()).toBe('notice');
    expect(page.find('[data-test="answer-text"]').text()).toBe('');

    answer.send(textEvent('The Fed '));
    await flushPromises();
    expect(page.find('[data-test="answer-text"]').text()).toBe('The Fed');
    answer.send(textEvent('cut rates [1].'));
    await flushPromises();
    expect(page.find('[data-test="answer-text"]').text()).toBe('The Fed cut rates [1].');
    // Folded under its count, as the list of all the sources is.
    expect(page.find('[data-test="cited-sources-toggle"]').text()).toBe('The answer cites one source');
    expect(page.find('[data-test="cited-sources"]').exists()).toBe(false);
    await page.find('[data-test="cited-sources-toggle"]').trigger('click');
    await flushPromises();
    expect(page.findAll('[data-test="cited-sources"] li').map(item => item.attributes('data-test'))).toEqual([
      'source-1'
    ]);

    answer.end();
    await flushPromises();
    expect(page.find('[data-test="sample-questions"]').exists()).toBe(false);
  });

  it('lists under the answer only the sources it cites, and keeps all of them one click away', async () => {
    const many = Array.from({ length: 60 }, (_, index) => ({
      number: index + 1,
      file: `data/truth/${index + 1}.md`,
      title: 'T',
      heading: '事件發生',
      heading_localizations: null,
      event_date: '2026-09-01'
    }));
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'q');

    answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, sources: many } });
    await flushPromises();
    // Before the first words: what was found is said in one line, not listed.
    expect(page.find('[data-test="all-sources-toggle"]').text()).toBe('Found 60 sources');
    expect(page.findAll('li[data-test^="source-"]')).toHaveLength(0);
    expect(page.find('[data-test="waiting"]').exists()).toBe(true);

    answer.send(textEvent('Rates rose [3][41], on [2026-11-05], with [3, 7]; [99] names no source.'));
    answer.end();
    await flushPromises();
    await vi.waitFor(() =>
      expect(page.find('[data-test="cited-sources-toggle"]').text()).toBe('The answer cites 3 sources')
    );
    await page.find('[data-test="cited-sources-toggle"]').trigger('click');
    await flushPromises();
    expect(page.findAll('[data-test="cited-sources"] li').map(item => item.attributes('data-test'))).toEqual([
      'source-3',
      'source-7',
      'source-41'
    ]);

    await page.find('[data-test="all-sources-toggle"]').trigger('click');
    await flushPromises();
    expect(page.findAll('[data-test="all-sources"] li')).toHaveLength(60);
  });

  it('says when the answer cites none of its sources, which stay one click away', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, 'q');

    answer.send(CONTEXT_EVENT);
    answer.send(textEvent('沒有引用的答案。'));
    answer.end();
    await flushPromises();

    await vi.waitFor(() => expect(page.find('[data-test="none-cited"]').text()).toBe('答案沒有引用任何出處。'));
    expect(page.find('[data-test="cited-sources-toggle"]').exists()).toBe(false);
    expect(page.find('[data-test="all-sources-toggle"]').text()).toBe('找到 2 個出處');
  });

  it('says, in the page’s language, when the question was searched as a whole', async () => {
    for (const [lang, line, date] of [
      ['zh-TW', '這個問題沒能拆成幾個部分，所以整句一起查。', '資料最新到 2026-09-17。'],
      [
        'en',
        'This question could not be split into parts, so it was searched as a whole.',
        'The data reaches 2026-09-17.'
      ]
    ] as const) {
      const answer = controlledAnswer();
      askMock.mockImplementationOnce(answer.events);
      const page = await open(CODEX_ONLY, `/?lang=${lang}`);
      await typeAndSend(page, 'q');
      answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, split_failed: true } });
      await flushPromises();

      expect(page.find('[data-test="split-failed"]').text()).toBe(line);
      expect(page.find('[data-test="latest-date"]').text()).toBe(date);
      answer.end();
      page.unmount();
    }
  });

  it('says that no prices were looked up when the split failed', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementationOnce(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, 'q');
    answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, split_failed: true } });
    await flushPromises();

    expect(page.find('[data-test="prices-not-looked-up"]').text()).toBe('這一題沒有查行情：拆題沒有完成。');
    expect(page.find('[data-test="prices"]').exists()).toBe(false);
  });

  it('folds the prices looked up under the answer, as the program was given them', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementationOnce(answer.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'q');
    answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, prices: PRICES } });
    answer.send(textEvent('006208 fell 2.48% on 2026-09-17 [1].'));
    answer.end();
    await flushPromises();

    const toggle = page.find('[data-test="prices-toggle"]');
    expect(toggle.text()).toMatch(
      /^Prices of 2 symbols looked up \(Yahoo Finance, with FinMind for the Taiwan days it lacks, read at .+\)$/
    );
    expect(page.find('[data-test="prices-content"]').exists()).toBe(false);

    await toggle.trigger('click');
    await flushPromises();
    const content = page.find('[data-test="prices-content"]');
    expect(content.text()).toContain(
      '006208.TW, 2026-09-17 to 2026-09-18: 2026-09-17 118.00 to 2026-09-18 119.00, +0.85%'
    );
    expect(content.text()).toContain('Could not read prices for NVDA: Yahoo Finance could not be read.');
    expect(content.text()).toContain('largest fall from a high 0.00%');
    expect(page.find('[data-test="prices-days"]').text()).toContain('2026-09-17121.00118.00-2.48%');
    const event = page.find('[data-test="prices-event-2026-09-16-fomc-raises-rate.md"]');
    expect(event.text()).toContain('2026-09-16-fomc-raises-rate.md, event date 2026-09-16, sources [1]');
    expect(event.text()).toContain('2026-09-17121.00118.00-2.48%+0.85%+1.70%');
    expect(event.text()).toContain('2026-09-17 from FinMind');
    expect(page.find('[data-test="prices-event-2026-09-16-cbc.md"]').text()).toContain(
      'The same as 2026-09-16-fomc-raises-rate.md.'
    );
    expect(page.find('[data-test="prices-left-out"]').text()).toBe(
      "3 more events' prices were not given to the program."
    );
  });

  it('shows the prices of a question about prices alone, with no source', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementationOnce(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, '006208 在 9 月 17 日的漲跌');
    answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, sources: [], prices: PRICES } });
    answer.send(textEvent('2026-09-17 收 118.00，跌 2.48%。'));
    answer.end();
    await flushPromises();

    await vi.waitFor(() => expect(page.find('[data-test="prices-toggle"]').text()).toMatch(/^查了 2 檔的行情/));
    expect(page.find('[data-test="none-cited"]').exists()).toBe(false);
    expect(page.find('[data-test="all-sources"]').exists()).toBe(false);
  });

  it('says in the page’s language why a symbol was not read, and how many rows were left out', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementationOnce(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, 'q');
    const noData = {
      ...PRICES,
      lookups: [
        {
          ...PRICES.lookups[1],
          symbol: 'ZZZZ',
          name: 'ZZZZ',
          not_read: { source: 'yahoo', reason: 'no_data' } as const
        }
      ],
      days_left_out: 12,
      period_events_left_out: 4
    };
    answer.send({ ...CONTEXT_EVENT, context: { ...CONTEXT_EVENT.context, prices: noData } });
    answer.send(textEvent('答案。'));
    answer.end();
    await flushPromises();

    await page.find('[data-test="prices-toggle"]').trigger('click');
    await flushPromises();
    const content = page.find('[data-test="prices-content"]').text();
    expect(content).toContain('ZZZZ 的行情讀不到：Yahoo Finance 沒有它的日線收盤。');
    expect(page.find('[data-test="prices-days-left-out"]').text()).toBe('另有 12 個交易日的行情沒有交給回答的程式。');
    expect(page.find('[data-test="prices-period-left-out"]').text()).toBe(
      '所問那幾天另有 4 個事件沒有交給回答的程式。'
    );
  });

  it('stops while the data is being searched, before any source arrives', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementationOnce(answer.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'first');
    expect(page.find('[data-test="searching"]').text()).toBe('Searching the news…');
    expect(page.find('[data-test="waiting"]').exists()).toBe(false);

    await page.find('[data-test="send-or-stop"]').trigger('click');
    await flushPromises();

    expect(page.find('[data-test="searching"]').exists()).toBe(false);
    const second = controlledAnswer();
    askMock.mockImplementationOnce(second.events);
    await typeAndSend(page, 'second');
    expect(askMock).toHaveBeenLastCalledWith(
      { question: 'second', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );
  });

  it('stops an answer being written and is ready for another question', async () => {
    const first = controlledAnswer();
    askMock.mockImplementationOnce(first.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'first');
    first.send(CONTEXT_EVENT);
    first.send(textEvent('partial'));
    await flushPromises();

    await page.find('[data-test="send-or-stop"]').trigger('click');
    await flushPromises();

    expect(page.find('[data-test="answer-text"]').text()).toBe('partial');
    expect(page.find('[data-test="answer-stopped"]').exists()).toBe(true);

    const second = controlledAnswer();
    askMock.mockImplementationOnce(second.events);
    await typeAndSend(page, 'second');
    expect(askMock).toHaveBeenLastCalledWith(
      { question: 'second', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );
  });

  it('keeps the text so far and shows the error under it when the answer breaks off', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'q');
    answer.send(CONTEXT_EVENT);
    answer.send(textEvent('so far'));
    await flushPromises();

    answer.fail({ source: 'backend', code: 'stream_error', reason: 'answer_failed', message: 'the program stopped' });
    await flushPromises();

    expect(page.find('[data-test="answer-text"]').text()).toBe('so far');
    const error = page.find('[data-test="answer-error"]').text();
    expect(error).toContain('The answer stopped with an error.');
    // The service's own message is for logs, in one language; the page says it in its own words.
    expect(error).not.toContain('the program stopped');
  });

  it('says a refused question could not be answered, not that it stopped midway', async () => {
    askMock.mockImplementation(async function* () {
      yield* [];
      throw {
        source: 'backend',
        code: 'rejected',
        reason: 'knowledge_base_empty',
        status: 503,
        message: 'the knowledge base is empty; run `chat-bridge ingest <folder>` first'
      };
    });
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'q');

    const error = page.find('[data-test="answer-error"]').text();
    expect(error).toContain('No news has been imported yet.');
    expect(error).toContain('start it again');
    expect(error).not.toContain('stopped with an error');
  });

  it('reads the login states again when the answering program has logged out, and shows the login screen', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY);
    expect(getProgramsMock).toHaveBeenCalledTimes(1);
    await typeAndSend(page, 'q');
    answer.send(CONTEXT_EVENT);
    await flushPromises();

    getProgramsMock.mockResolvedValue([
      { program: 'claude-code', state: 'not logged in' },
      { program: 'codex', state: 'not logged in' }
    ]);
    answer.fail({
      source: 'backend',
      code: 'stream_error',
      reason: 'not_logged_in',
      message: 'Codex is not logged in'
    });
    await flushPromises();

    expect(getProgramsMock).toHaveBeenCalledTimes(2);
    expect(page.find('[data-test="login-gate"]').exists()).toBe(true);
    expect(page.find('[data-test="chat-open"]').exists()).toBe(false);
  });

  it('says what went wrong in the page’s language, not in the service’s or the library’s words', async () => {
    askMock.mockImplementation(async function* () {
      yield* [];
      throw { source: 'network', code: 'network_error', message: 'Network Error' };
    });
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, '聯準會降息了嗎？');

    const error = page.find('[data-test="answer-error"]').text();
    expect(error).toContain('連不到聊天服務。');
    expect(error).toContain('uv run chat-bridge');
    expect(error).not.toContain('Network Error');
  });

  it('sends each question on its own and keeps earlier exchanges on screen', async () => {
    const first = controlledAnswer();
    askMock.mockImplementationOnce(first.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'first');
    first.send(CONTEXT_EVENT);
    first.send(textEvent('one'));
    first.end();
    await flushPromises();

    const second = controlledAnswer();
    askMock.mockImplementationOnce(second.events);
    await typeAndSend(page, 'second');
    second.send(CONTEXT_EVENT);
    second.send(textEvent('two'));
    second.end();
    await flushPromises();

    expect(askMock).toHaveBeenLastCalledWith(
      { question: 'second', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );
    expect(page.findAll('[data-test="answer-text"]').map(text => text.text())).toEqual(['one', 'two']);
  });
});

describe('which program answers', () => {
  it('with one logged in, names it in the address and offers only it', async () => {
    const page = await open(CODEX_ONLY);

    expect(router.currentRoute.value.query.program).toBe('codex');
    const picker = page.find('[data-test="program-picker"]');
    expect(picker.text()).toContain('Claude Code');
    expect(picker.text()).toContain('Not logged in');
    expect(picker.findAll('button[disabled], input[disabled]').length).toBeGreaterThan(0);
  });

  it('with both logged in, lets the user choose, keeps the choice in the address and answers with it', async () => {
    askMock.mockImplementation(controlledAnswer().events);
    const page = await open(BOTH);
    expect(router.currentRoute.value.query.program).toBe('claude-code');

    await router.push({ query: { ...router.currentRoute.value.query, program: 'codex' } });
    await flushPromises();
    await typeAndSend(page, 'q');

    expect(askMock).toHaveBeenCalledWith(
      { question: 'q', program: 'codex', effort: 'medium', model: 'default' },
      expect.any(AbortSignal)
    );
  });

  it('corrects an address naming a program that is not logged in', async () => {
    await open(CODEX_ONLY, '/?lang=en&program=claude-code');
    expect(router.currentRoute.value.query.program).toBe('codex');
  });
});

describe('the tokens a question used', () => {
  async function answered(lang: string, ...events: ChatEvent[]): Promise<VueWrapper> {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY, `/?lang=${lang}`);
    await typeAndSend(page, 'q');
    answer.send(CONTEXT_EVENT);
    for (const event of events) answer.send(event);
    answer.end();
    await flushPromises();
    return page;
  }

  it('says them under the answer once it has ended, after the sources and the date', async () => {
    const page = await answered('en', textEvent('Rates rose [1].'), completedEvent());

    await vi.waitFor(() =>
      expect(page.find('[data-test="usage"]').text()).toBe('This question used 95,050 tokens (93,000 in, 2,050 out)')
    );
    expect(page.find('[data-test="usage-incomplete"]').exists()).toBe(false);
    const block = page.find('[data-test="sources"]').html();
    expect(block.indexOf('data-test="latest-date"')).toBeLessThan(block.indexOf('data-test="usage"'));
  });

  it('says them in Traditional Chinese, and that a run reporting none is not counted', async () => {
    const page = await answered('zh-TW', textEvent('利率上升 [1]。'), completedEvent({ unreported_runs: 1 }));

    await vi.waitFor(() =>
      expect(page.find('[data-test="usage"]').text()).toBe('這一題用了 95,050 個 token（輸入 93,000、輸出 2,050）')
    );
    expect(page.find('[data-test="usage-incomplete"]').text()).toBe('有 1 次執行沒有回報用量，數字不含那幾次。');
  });

  it('says nothing about tokens for an answer that broke off', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY);
    await typeAndSend(page, 'q');
    answer.send(CONTEXT_EVENT);
    answer.send(textEvent('Rates'));
    answer.fail(new Error('broke off'));
    await flushPromises();

    expect(page.find('[data-test="usage"]').exists()).toBe(false);
  });
});

describe('how hard the program thinks', () => {
  function effortSelect(page: VueWrapper) {
    return page.findComponent(EffortPicker).findComponent({ name: 'Select' });
  }

  function labels(page: VueWrapper): string[] {
    return (effortSelect(page).props('items') as { label: string }[]).map(item => item.label);
  }

  it('offers Fast, Default and Precise under the question box, with Default chosen and in the address', async () => {
    const page = await open(CODEX_ONLY);

    expect(page.find('[data-slot="footer"] [data-test="effort"]').exists()).toBe(true);
    expect(labels(page)).toEqual(['Fast', 'Default', 'Precise']);
    expect(effortSelect(page).props('modelValue')).toBe('medium');
    expect(router.currentRoute.value.query.effort).toBe('medium');
  });

  it('names the levels in Traditional Chinese on the Chinese page', async () => {
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');

    expect(labels(page)).toEqual(['快速', '預設', '精準']);
  });

  it('sends a question at the level chosen and keeps the choice in the address', async () => {
    askMock.mockImplementation(controlledAnswer().events);
    const page = await open(CODEX_ONLY);

    effortSelect(page).vm.$emit('update:modelValue', 'low');
    await flushPromises();
    await typeAndSend(page, 'q');

    expect(router.currentRoute.value.query.effort).toBe('low');
    expect(askMock).toHaveBeenCalledWith(
      { question: 'q', program: 'codex', effort: 'low', model: 'default' },
      expect.any(AbortSignal)
    );
  });

  it('opens at the level the address names', async () => {
    const page = await open(CODEX_ONLY, '/?lang=en&effort=high');

    expect(effortSelect(page).props('modelValue')).toBe('high');
  });

  it('chooses Default for a level the page does not offer and corrects the address', async () => {
    const page = await open(CODEX_ONLY, '/?lang=en&effort=max');

    expect(effortSelect(page).props('modelValue')).toBe('medium');
    expect(router.currentRoute.value.query.effort).toBe('medium');
  });
});

describe('the model that answers', () => {
  function modelSelect(page: VueWrapper) {
    return page.findComponent(ModelPicker).findComponent({ name: 'Select' });
  }

  function labels(page: VueWrapper): string[] {
    return (modelSelect(page).props('items') as { label: string }[]).map(item => item.label);
  }

  it("offers the answering program's models under the question box, with its default chosen and in the address", async () => {
    const page = await open(CODEX_ONLY);

    expect(page.find('[data-slot="footer"] [data-test="model"]').exists()).toBe(true);
    expect(labels(page)).toEqual(['Default model', 'GPT-A']);
    expect(modelSelect(page).props('modelValue')).toBe('default');
    expect(router.currentRoute.value.query.model).toBe('default');
  });

  it('names the default in Traditional Chinese on the Chinese page', async () => {
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');

    expect(labels(page)).toEqual(['預設模型', 'GPT-A']);
  });

  it('sends a question on the model chosen and keeps the choice in the address', async () => {
    askMock.mockImplementation(controlledAnswer().events);
    const page = await open(CODEX_ONLY);

    modelSelect(page).vm.$emit('update:modelValue', 'gpt-a');
    await flushPromises();
    await typeAndSend(page, 'q');

    expect(router.currentRoute.value.query.model).toBe('gpt-a');
    expect(askMock).toHaveBeenCalledWith(
      { question: 'q', program: 'codex', effort: 'medium', model: 'gpt-a' },
      expect.any(AbortSignal)
    );
  });

  it('lists the other program’s models when the program changes, and falls back to the first it lists', async () => {
    const page = await open(BOTH, '/?lang=en&program=codex&model=gpt-a');
    expect(modelSelect(page).props('modelValue')).toBe('gpt-a');

    await router.push({ query: { ...router.currentRoute.value.query, program: 'claude-code' } });
    await flushPromises();

    expect(labels(page)).toEqual(['Opus', 'Sonnet']);
    expect(modelSelect(page).props('modelValue')).toBe('opus');
    expect(router.currentRoute.value.query.model).toBe('opus');
  });

  it("does not take Codex's default for Claude Code's: an address naming it gets Claude Code's first", async () => {
    const page = await open(BOTH, '/?lang=en&program=claude-code&model=default');

    expect(modelSelect(page).props('modelValue')).toBe('opus');
    expect(router.currentRoute.value.query.model).toBe('opus');
  });

  it('shows no model choice and names no model when the models cannot be read', async () => {
    getModelsMock.mockRejectedValue(new Error('no models'));
    askMock.mockImplementation(controlledAnswer().events);
    const page = await open(CODEX_ONLY);

    expect(page.findComponent(ModelPicker).exists()).toBe(false);
    await typeAndSend(page, 'q');

    expect(askMock).toHaveBeenCalledWith(
      { question: 'q', program: 'codex', effort: 'medium', model: undefined },
      expect.any(AbortSignal)
    );
  });

  it('keeps a model the address names until the login states are read', async () => {
    getProgramsMock.mockReturnValue(new Promise(() => {}));
    ({ wrapper, router } = await mountView(ChatPage, { path: '/?lang=en&model=gpt-a' }));
    await flushPromises();

    expect(router.currentRoute.value.query.model).toBe('gpt-a');
  });
});

describe('the language in the address', () => {
  /** The browser's preferred languages, most preferred first, as the page reads them. */
  function preferLanguages(...languages: string[]): void {
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(languages);
  }

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it.each([
    { browser: ['en-US', 'en'], page: 'en', sample: 'Which of the Fed’s moves' },
    { browser: ['zh-TW', 'zh'], page: 'zh-TW', sample: '聯準會在這近半年的動向' },
    { browser: ['zh-CN', 'zh'], page: 'zh-TW', sample: '聯準會在這近半年的動向' },
    { browser: ['ja-JP', 'ja'], page: 'en', sample: 'Which of the Fed’s moves' },
    { browser: ['ja-JP', 'zh-TW', 'en'], page: 'zh-TW', sample: '聯準會在這近半年的動向' }
  ])(
    'with no language in the address, a browser preferring $browser opens in $page',
    async ({ browser, page: language, sample }) => {
      preferLanguages(...browser);
      const page = await open(CODEX_ONLY, '/');

      expect(router.currentRoute.value.query.lang).toBe(language);
      expect(page.find('[data-test="sample-questions"]').text()).toContain(sample);
      expect(document.documentElement.lang).toBe(language);
    }
  );

  it('opens in the language the address names, whatever the browser prefers', async () => {
    preferLanguages('en-US', 'en');
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');

    expect(router.currentRoute.value.query.lang).toBe('zh-TW');
    expect(page.find('[data-test="sample-questions"]').text()).toContain('聯準會在這近半年的動向');
  });

  it('switches language from the bar on top, keeps it in the address and leaves the answers as they are', async () => {
    const answer = controlledAnswer();
    askMock.mockImplementation(answer.events);
    const page = await open(CODEX_ONLY, '/?lang=zh-TW');
    await typeAndSend(page, 'q');
    answer.send(CONTEXT_EVENT);
    answer.send(textEvent('答案'));
    answer.end();
    await flushPromises();

    page.findComponent({ name: 'Select' }).vm.$emit('update:modelValue', 'en');
    await flushPromises();

    expect(router.currentRoute.value.query.lang).toBe('en');
    expect(document.documentElement.lang).toBe('en');
    expect(page.find('[data-test="question-box"]').attributes('placeholder')).toBe(
      'Ask about the documents in the knowledge base…'
    );
    // The answer stays as it is; the page's own words around it follow the switch.
    expect(page.text()).toContain('答案');
    await page.find('[data-test="all-sources-toggle"]').trigger('click');
    await flushPromises();
    expect(page.find('[data-test="notice"]').text()).toBe('notice');
    expect(page.find('[data-test="source-1"]').text()).toContain('Evidence of market impact');

    page.findComponent({ name: 'Select' }).vm.$emit('update:modelValue', 'zh-TW');
    await flushPromises();
    expect(page.find('[data-test="notice"]').text()).toBe('聲明');
    expect(page.find('[data-test="source-1"]').text()).toContain('影響股市證據');
  });
});
