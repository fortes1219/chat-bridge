# Tasks: Bilingual interview deck

- [x] Create both decks and the shared effect strategy, examples and custom layout.
- [x] Add contract validation, pinned dependencies, and a bilingual production build.
- [x] Inspect both decks, exercise the contract and static fallbacks, and audit the lockfile.
- [x] Prepare the changed files and a suggested commit message for the maintainer.

## Verification

- A clean `npm ci --ignore-scripts` completed. The redesigned decks pass `npm run build` and the 16-slide contract check in both locales.
- Negative checks rejected a missing ID, duplicate ID, unregistered ID, mismatched deck, effect declared in a slide and invalid example key.
- Local Chrome rendered all 32 slide views. The retrieval scene changed from 0/9 to 7/9 in both languages. Reduced-motion, unavailable-WebGL and both print views used the static rendering.
- Comparing canvas captures confirmed the camera moves before input and seven rate-policy slots rise after selecting split queries. Visual review shortened dense English table and evaluation copy before the last pass.
- The effect pass exercised all six new timelines by keyboard in both locales, including reverse steps. It also verified direct controls, the shared 3D baseline and recovery states, the Socket.IO marker's movement, and complete print and reduced-motion content.
- The contract check rejected an inline click override and an unrecognized retrieval view.
- The cover pass checked the full-bleed illustration, bilingual heading layout, and start links in Chrome. Both print covers displayed the illustration with the animation and start control suppressed. The 32 slide views also passed the regression pass.
- The light sweep pass built both decks and verified movement on the artwork, highlighted title, and start control in Chrome. Both covers stayed steady under reduced motion and in print. All 32 slide views passed again.
- The held-out question pass built 17 slides per deck. Chrome showed all seven rows in both locales and verified forward and backward navigation between the last recall reveal, the question list, and the trade-offs slide. The 34 slide views passed, including print.
- The keyword reveal pass verified that all seven questions start with plain text, show both highlight colors after one step, and return to plain text on the previous step. Chrome rendered all 34 slide views and verified the highlighted static view in reduced-motion and print modes.
- `npm audit --audit-level=low` reported zero advisories after resolving the indirect dependencies recorded in the research.
- The held-out question pass reported one low-severity Hono advisory (GHSA-fchq-xxfc-3c5m) in the existing Slidev lockfile. The lockfile was unchanged in this pass.
- GitHub Actions dispatch and the public endpoint remain unverified. The maintainer owns the commit and publish decision.
