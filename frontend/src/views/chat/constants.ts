import type { Program, ProgramState } from '@/service/api/programs';
import type { Effort } from '@/service/api/chat';
import type { MessageSchema } from '@/i18n';

/** Product names, the same in every language. */
export const PROGRAM_NAMES: Record<Program, string> = {
  'claude-code': 'Claude Code',
  codex: 'Codex'
};

/** The command each program logs in with. */
export const LOGIN_COMMANDS: Record<Program, string> = {
  'claude-code': 'claude auth login',
  codex: 'codex login'
};

/**
 * How each program is installed, from its own README: Claude Code's recommended installers
 * (anthropics/claude-code README "Get started"), Codex from npm (openai/codex README). Node.js is
 * already on the machine, since the page is built with it.
 */
export const INSTALL_COMMANDS: Record<Program, readonly { system?: string; command: string }[]> = {
  'claude-code': [
    { system: 'Windows (PowerShell)', command: 'irm https://claude.ai/install.ps1 | iex' },
    { system: 'macOS / Linux', command: 'curl -fsSL https://claude.ai/install.sh | bash' }
  ],
  codex: [{ command: 'npm install -g @openai/codex' }]
};

/** The service's order when no program is named: the first one logged in answers. */
export const PROGRAM_ORDER: readonly Program[] = ['claude-code', 'codex'];

/** The levels the page offers, from the fastest. Higher levels the programs have are not offered. */
export const EFFORT_ORDER: readonly Effort[] = ['low', 'medium', 'high'];

/** The level chosen until the person picks another: the service's own when none is sent. */
export const DEFAULT_EFFORT: Effort = 'medium';

/** Codex's run without a named model, its own default; the page names it in its language. */
export const DEFAULT_MODEL = 'default';

/** The message key of each level's label. */
export const EFFORT_KEYS: Record<Effort, keyof MessageSchema['chat']['effort']> = {
  low: 'fast',
  medium: 'default',
  high: 'precise'
};

/** The message key of each login state, for its label and for its next step. */
export const STATE_KEYS: Record<ProgramState['state'], keyof MessageSchema['loginState']> = {
  'logged in': 'loggedIn',
  'not logged in': 'notLoggedIn',
  'not installed': 'notInstalled',
  unknown: 'unknown'
};
