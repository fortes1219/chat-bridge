import { computed, watch, type ComputedRef } from 'vue';
import { useRoute, useRouter, type LocationQuery } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { usePreferredLanguages } from '@vueuse/core';
import { LOCALES, localeForBrowser, type Locale } from '@/i18n';
import type { Effort } from '@/service/api/chat';
import type { ModelOption, Program, ProgramModels, ProgramState } from '@/service/api/programs';
import { DEFAULT_EFFORT, EFFORT_ORDER, PROGRAM_ORDER } from '../constants';

/** The address query keys; the page keeps no other state in the address. */
const LANGUAGE_KEY = 'lang';
const PROGRAM_KEY = 'program';
const EFFORT_KEY = 'effort';
const MODEL_KEY = 'model';
const ADDRESS_KEYS = [LANGUAGE_KEY, PROGRAM_KEY, EFFORT_KEY, MODEL_KEY] as const;

export interface UseAddressState {
  language: ComputedRef<Locale>;
  /** Programs logged in, in the service's order. */
  loggedIn: ComputedRef<Program[]>;
  /** The program that answers: the one the address names when it is logged in, else the first logged in. */
  program: ComputedRef<Program | null>;
  /** The level the next question is answered at: the one the address names when it is offered, else the default. */
  effort: ComputedRef<Effort>;
  /** The models the answering program offers, its default first; none until they are read. */
  models: ComputedRef<readonly ModelOption[]>;
  /**
   * The model the next question is answered on: the one the address names when the program offers it,
   * else its default. None while the models are not known, and the question then names none: the
   * service answers on the program's default.
   */
  model: ComputedRef<string | undefined>;
  chooseLanguage(language: Locale): void;
  chooseProgram(program: Program): void;
  chooseEffort(effort: Effort): void;
  chooseModel(model: string): void;
}

function isLocale(value: unknown): value is Locale {
  return typeof value === 'string' && (LOCALES as readonly string[]).includes(value);
}

function isEffort(value: unknown): value is Effort {
  return typeof value === 'string' && (EFFORT_ORDER as readonly string[]).includes(value);
}

/**
 * The language, the answering program, its level and its model, kept in the address so a reload or a shared
 * link opens the same view. A user's choice is a `push`; correcting the address to a valid value is
 * a `replace`, made only once the login states are known, and never when it already matches.
 */
export function useAddressState(
  states: ComputedRef<ProgramState[]>,
  listed: ComputedRef<ProgramModels[]>
): UseAddressState {
  const route = useRoute();
  const router = useRouter();
  const { locale } = useI18n({ useScope: 'global' });

  const browserLanguages = usePreferredLanguages();

  // The address decides: a language chosen on the page or in a shared link. A first visit, with
  // none in the address, takes the browser's preferred language; it is then written to the address.
  const language = computed<Locale>(() => {
    const raw = route.query[LANGUAGE_KEY];
    return isLocale(raw) ? raw : localeForBrowser(browserLanguages.value);
  });

  const loggedIn = computed<Program[]>(() =>
    PROGRAM_ORDER.filter(program =>
      states.value.some(state => state.program === program && state.state === 'logged in')
    )
  );

  const program = computed<Program | null>(() => {
    const raw = route.query[PROGRAM_KEY];
    return loggedIn.value.find(candidate => candidate === raw) ?? loggedIn.value[0] ?? null;
  });

  // A level the page does not offer, such as a higher one typed into the address, is Default.
  const effort = computed<Effort>(() => {
    const raw = route.query[EFFORT_KEY];
    return isEffort(raw) ? raw : DEFAULT_EFFORT;
  });

  const models = computed<readonly ModelOption[]>(
    () => listed.value.find(entry => entry.program === program.value)?.models ?? []
  );

  // A model the program does not offer, such as another program's after a switch, is its default:
  // the first it lists.
  const model = computed<string | undefined>(() => {
    const raw = route.query[MODEL_KEY];
    const offered = models.value;
    return offered.find(option => option.id === raw)?.id ?? offered[0]?.id;
  });

  // The document's language follows the page's, so the browser and a screen reader read an
  // English page as English.
  watch(
    language,
    value => {
      locale.value = value;
      document.documentElement.lang = value;
    },
    { immediate: true }
  );

  watch(
    [language, program, effort, model],
    () => {
      const wanted: LocationQuery = { ...route.query, [LANGUAGE_KEY]: language.value, [EFFORT_KEY]: effort.value };
      // The model is checked against the program's list, known only once the states and the models
      // are read; until then the address keeps the one it names.
      if (program.value !== null) wanted[PROGRAM_KEY] = program.value;
      if (program.value !== null && model.value !== undefined) wanted[MODEL_KEY] = model.value;
      const same = ADDRESS_KEYS.every(key => route.query[key] === wanted[key]);
      if (same) return;
      void router.replace({ query: wanted });
    },
    { immediate: true }
  );

  function choose(key: string, value: string): void {
    if (route.query[key] === value) return;
    void router.push({ query: { ...route.query, [key]: value } });
  }

  return {
    language,
    loggedIn,
    program,
    effort,
    models,
    model,
    chooseLanguage: value => choose(LANGUAGE_KEY, value),
    chooseProgram: value => choose(PROGRAM_KEY, value),
    chooseEffort: value => choose(EFFORT_KEY, value),
    chooseModel: value => choose(MODEL_KEY, value)
  };
}
