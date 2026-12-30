---
layout: research
slideId: cover
locale: en
theme: default
routerMode: hash
colorSchema: light
aspectRatio: 16/9
fonts:
  provider: none
title: chat-bridge · Portfolio research
appearance: ink
composition: cover
---

# Which market news<br>matters to <span class="cover-accent">my holdings?</span>

<p class="lead">Market event search and portfolio allocation review for Taiwan and US equities</p>

---
layout: research
slideId: workflow
locale: en
---

# From a question about your holdings to a proposal

> What do the Fed's latest rate decision and big tech's AI spending mean for my holdings in TSMC and 0050?

<div class="summary-grid">
<section><h2>Include your holdings</h2><p>The chat includes your current holdings and allocation rules when you ask a question.</p></section>
<section><h2>Check the citations</h2><p>Open the sources to see each document's name, section heading, and event date.</p></section>
<section><h2>Preview a proposal</h2><p>Ask for new target weights, compare them with your existing targets, and decide whether to apply them.</p></section>
</div>

---
layout: research
slideId: corpus
locale: en
---

# One file per market event

<div class="case-grid">

<div>

<div class="display-stat"><span>71</span><p>event files describing what happened and which assets were involved</p></div>

<p class="caption">The sample import produced 316 passages.</p>
</div>

<div>

**Metadata** records the event date, tickers, categories, keywords, and sources.

**Body text** separates event facts, market moves and how sources explain them, and the assets involved.

**Price tables** list closing prices and percentage changes separately. Explanations stay linked to the sources that report them.

</div>
</div>

---
layout: research
slideId: normalization
locale: en
---

# Make Taiwan market terms searchable

| Taiwan market term | How the system handles it |
| --- | --- |
| 1,774.18 × TWD 100 million | Write TWD 177.418 billion to keep the currency and precision. |
| One rate-hike increment | Write 0.25 percentage points and keep the source's timing and conditions. |
| Feiban | Also search for the Philadelphia Semiconductor Index by its Chinese name and ticker SOX. |
| Central bank | Keep the term and use context to identify the institution. |

<p class="caption">Group English names, Chinese names, and tickers for the same concept. Ambiguous terms stay as written.</p>

---
layout: research
slideId: ingest
locale: en
composition: diagram
---

# A retrieved passage still points to its source

Keep the heading path for Markdown and Word and the page number for PDF. On reimport, compare SHA-256 fingerprints and skip unchanged files.

---
layout: research
slideId: hybrid
locale: en
composition: diagram
---

# Semantic matching and keyword search work together

bge-m3 and pgvector find passages by meaning. For full-text search, jieba tokenizes Chinese text and PostgreSQL matches company names, tickers, and aliases. Standard search takes 20 candidates from each path and merges their ranks with RRF.

---
layout: research
slideId: failure
locale: en
appearance: ink
composition: scene
---

# Where the first search missed rate-policy evidence

The question covered **rates, AI capital spending, TSMC, 0050, US tech indexes, and institutional views**.

Searching the full question sent only the top eight passages to the model. None of the nine expected rate-policy sources made it through.

---
layout: research
slideId: retrieval
locale: en
appearance: ink
composition: scene
---

# Search each subtopic

Keep the original top eight. Run a broader search for the top 30.

Search up to eight subtopics, up to eight passages each.

**Merge and deduplicate.** Keep each subtopic's evidence and list each passage once.

<p class="caption">Select Split queries to reveal the recovered rate-policy sources.</p>

---
layout: research
slideId: evaluation
locale: en
composition: diagram
---

# Does splitting the query help on seven new questions?

I tagged 25 news items and three price tables that these questions should retrieve. Then I checked what actually reached the model.

---
layout: research
slideId: held-out-questions
locale: en
composition: diagram
---

# Seven held-out questions

The six-topic query missed all nine rate-policy sources in its top eight. These seven vary the topic and wording to test retrieval gaps and answers with missing evidence.

---
layout: research
slideId: tradeoffs
locale: en
composition: diagram
---

# Why I split the query

I increased retrieval to 50 passages. It still found none of the rate-policy news.

With bge-reranker-v2-m3, reranking added about 36 seconds per query after warm-up. That was too long for a chat.

Searching each subtopic separately took one extra model call and recovered seven of the nine rate-policy sources.

---
layout: research
slideId: grounding
locale: en
---

# Retrieval and answer quality need separate checks

<div class="case-grid">

<div>

<div class="display-stat"><span>14</span><p>answers across seven questions and two CLIs</p></div>

</div>

<div>

**Check for omissions.** Ten answers covered every expected point. Four missed one item each, traceable to documents absent from retrieval.

**Check the figures.** About 200 values were checked against cited sources. No transcription errors were found. One answer reversed the order of two reporting periods.

</div>
</div>

---
layout: research
slideId: proposal
locale: en
---

# Preview portfolio allocation changes

1. The model proposes new target weights for existing assets, explains the changes, and cites its sources.
2. The backend shows how much each weight would change and checks whether the total is 100% and any holding exceeds the user's cap.
3. Target weights update after the user approves the proposal.

---
layout: research
slideId: controls
locale: en
---

# The model proposes. The user decides.

On approval, the backend checks that the proposal is pending and updates target weights and proposal status in one transaction.

<div class="summary-grid">
<section><h2>CLI input</h2><p>The CLI gets the question, passages, and holdings. The chat runner restricts tools per CLI.</p></section>
<section><h2>Backend validation</h2><p>The backend supplies sources, a disclosure, and computed figures. A malformed proposal can still leave a text answer.</p></section>
<section><h2>User approval</h2><p>Target weights update only after the user approves a pending proposal.</p></section>
</div>

---
layout: research
slideId: operations
locale: en
composition: diagram
---

# Quotes and chat responses travel separately

Users get answers through their own Claude Code or Codex accounts. Chat responses and proposals use SSE. Quote updates use Socket.IO. FinMind and public exchange data can fill in missing previous closes for Taiwan equities.

<p class="caption">oRPC and Zod check frontend contracts. TanStack Query manages server state.</p>

---
layout: research
slideId: delivery
locale: en
---

# How I verified AI-assisted work

<div class="summary-grid">
<section><h2>Before coding</h2><p>Use Spec Kit to document the requirements, why each package was chosen, and the acceptance criteria.</p></section>
<section><h2>During implementation</h2><p>Keep implementation and review separate. A Claude Code hook blocks edits when the specification is missing.</p></section>
<section><h2>Before handoff</h2><p>Run fixed questions to catch search regressions, then test held-out questions and manually check answers against their sources.</p></section>
</div>

<p class="caption">I kept the inputs, retrieved evidence, and answers so I can walk through the original results.</p>

---
layout: research
slideId: limits
locale: en
---

# Live demo | From news to a proposal

> How do the Fed's latest rate decision and big tech's AI spending affect my TSMC and 0050 holdings? If you suggest changes, give the weights and explain why.

1. **Read the answer.** See how rates and AI spending relate to each holding.
2. **Open a citation.** Check the claim against the source and verify the event date.
3. **Review the proposal.** Compare the original and suggested weights, then approve or decline.

<code class="shortcut">uv run chat-bridge</code>
