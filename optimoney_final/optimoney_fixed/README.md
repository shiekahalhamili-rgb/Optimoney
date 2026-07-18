# Optimoney — AI Financial Banking Dashboard

A premium, banking-style AI financial assistant. Upload transactions (or use
the bundled default dataset, which loads automatically) and get an instant
dashboard plus an AI advisor chat — powered entirely by a local model
through **Ollama**.

Backend: **Flask** (REST API only). Frontend: **plain HTML/CSS/vanilla JS +
Chart.js**, completely separate from the backend.

```
project/
├── backend/
│   ├── app.py               Flask app, REST endpoints, auto-loads default dataset on startup
│   ├── ai.py                  Official `ollama` package integration + conversation history
│   ├── classifier.py          TF-IDF + Logistic Regression transaction categorizer
│   ├── predictor.py           Burn rate, balance forecast, health score, risk level
│   ├── excel_processor.py     Upload parsing, cleaning, per-customer isolation
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css               Premium banking design (navy / emerald / white / gray)
│   ├── translations.js         English / Arabic dictionary + i18n/tf() helpers
│   ├── js/
│   │   ├── main.js             App state, startup, upload modal, language switch, mobile drawers
│   │   ├── dashboard.js        Headline metrics, health gauge, insights, recommendations, transactions
│   │   ├── charts.js           Spending trend + category doughnut (Chart.js)
│   │   ├── goals.js            Savings Goal Planner
│   │   ├── whatif.js           "What Happens If...?" simulator
│   │   └── chat.js             AI advisor chat panel
│   └── assets/
│       └── vendor/             Self-hosted Chart.js / marked / DOMPurify (no external CDN calls)
├── uploads/                     uploaded files land here
└── saudi_transactions_synthetic.xlsx    default dataset, auto-loaded on startup
```

## What changed in this update

This pass fixed everything that was actually broken, plus a round of polish.
Backend prediction/classification logic is unchanged.

**Bugs fixed**

1. **Charts, Insights, and Transactions could all go dark together.** The
   dashboard fetched all four sections (`dashboard`, `charts`, `insights`,
   `transactions`) as one `Promise.all` — if any single one failed, *none*
   of them would render, even the ones that had succeeded. Rewritten with
   `Promise.allSettled` so each card renders independently. If the chart
   library itself ever fails to load, the chart cards now show a clear
   "chart couldn't be displayed" message instead of leaving the rest of the
   page blank, and a one-line toast explains that some parts couldn't load.
2. **A crash-on-use bug in Goals and What-If.** Both features called a
   `tf()` (parameterized translation) helper that was never defined —
   `tf("goalSuggestAlt", {...})` and `tf("whatIfSavingsUp"/"whatIfSavingsDown", {...})`
   threw a `ReferenceError` the moment a goal was infeasible or a what-if
   scenario changed savings, silently breaking both cards. `tf()` is now
   implemented in `translations.js`.
3. **~40 missing translation keys.** The sidebar nav (Analytics / Insights /
   Planning / Transactions), the EOM balance card, the health-score band
   ("Excellent" / "Good" / "Fair" / "Needs attention"), the trend and
   confidence badges, the whole Goal Planner and What-If cards, and several
   toasts had no entry in the dictionary at all. Some silently fell back to
   the hardcoded English text (so Arabic never showed a translation);
   others — the health band, trend badge, and confidence badge — had no
   English fallback either, so they were rendering literal keys like
   `healthGood` and `trendUp` **in both languages**. All keys are now
   present for both `en` and `ar`.
4. **Recommendations, Insights, and What-If were English-only sentences.**
   These are generated server-side from templates, and the backend never
   received the selected language, so switching to Arabic translated every
   label *except* these free-text sentences. `app.py` now accepts a `lang`
   parameter on `/api/dashboard`, `/api/insights`, and `/api/whatif`, and
   generates real Arabic phrasing (not transliteration) for every
   recommendation, insight, and what-if label, with category names mapped
   through the same dictionary the frontend uses.
5. **What-If couldn't understand its own Arabic suggestion chips.** The
   scenario parser (`parse_scenario`) only matched English keywords, so the
   three built-in Arabic suggestion chips — and any Arabic scenario a user
   typed — always returned "couldn't understand that scenario," even though
   English scenarios worked fine. Arabic keyword patterns (and reversed
   verb/noun order, e.g. "زاد إيجاري" vs "إيجاري زاد") were added alongside
   the English ones; all six suggestion chips (3 English + 3 Arabic) are
   verified working end-to-end.
6. **Reliance on three external CDNs.** Chart.js, marked, and DOMPurify were
   loaded from cdnjs at runtime — a network hiccup or blocked CDN meant a
   blank dashboard and broken chat formatting with no explanation. All three
   are now bundled locally under `frontend/assets/vendor/`, so the app has
   no runtime dependency on any CDN.
7. **Mobile navigation was a dead end.** Below ~880px the sidebar (account
   switcher, section nav) and the AI chat panel simply disappeared —
   `display: none` — with no way to reach them. They're now slide-in
   drawers, opened via a hamburger button and a chat button in the navbar,
   closed by tapping the backdrop or Escape.

**Polish**

- The active sidebar-nav item now updates as you scroll past each section
  (not just on click), via an `IntersectionObserver`.
- Full language switching: every UI string (nav, cards, chart titles,
  buttons, chat, toasts, loading/error messages) switches instantly,
  Arabic flips the page to RTL, and category names in the doughnut chart
  and transaction list are translated too.
- Markdown rendering: AI responses are parsed with `marked.js` and
  sanitized with `DOMPurify` before rendering, so headings, bold text,
  lists, and tables display properly instead of raw `**`/`#`/`-` symbols.
- Card entrance animations, hover lift on cards, icon badges on metric
  cards, and hover/focus states throughout.



1. **Install and start Ollama** (if you haven't already):
   ```bash
   ollama serve
   ```

2. **Pull the model.** The app is configured for `minimax-m3:cloud` (set in
   `backend/ai.py`, `MODEL_NAME = "minimax-m3:cloud"`):
   ```bash
   ollama pull minimax-m3:cloud
   ```
   `MODEL_NAME` is the single place controlling which model the whole app
   uses — change it there if you use a different local model.

3. **Install backend dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Run the backend:**
   ```bash
   python app.py
   ```
   On startup it looks for `saudi_transactions_synthetic.xlsx` in the
   project root and loads it automatically — you'll see a confirmation line
   in the terminal (`[startup] Loaded default dataset: ... (150 customers)`).

5. Open **http://localhost:8000** — Flask serves the frontend directly, so
   the dashboard is usable immediately, no upload required.

## User flow

Open the site → the default dataset is already loaded → dashboard appears →
ask the AI advisor anything, in English or Arabic → optionally upload your
own file via the navbar button to replace the active dataset.

## Notes on the current build

- **AI integration**: `backend/ai.py` uses the official `ollama` Python
  package exactly as specified — `ollama.chat(model=MODEL_NAME, messages=messages)`
  — with no cloud AI service anywhere in the code path. `ollama.ResponseError`
  and connection failures are both caught and turned into friendly,
  actionable error messages instead of crashing the app.
- **Conversation history**: kept per customer in `ai.ConversationStore`, so
  follow-up questions work naturally within a session. The system prompt
  (financial context + language) is rebuilt fresh on every turn and placed
  at the front of the message list — so switching language mid-conversation
  takes effect immediately without losing prior turns. History is capped at
  20 messages per customer and reset automatically when you switch accounts.
- **Bilingual UI**: `translations.js` holds the full EN/AR dictionary;
  switching language instantly re-renders all labelled UI text, flips the
  page to `dir="rtl"` for Arabic (sidebar/chat panel mirror sides, bubble
  corners, icons), and is sent along with every AI request so responses come
  back in the selected language.
- **Dashboard**: intentionally limited to the 5 numbers specified (balance,
  income, expenses, savings, health score) plus exactly two charts (monthly
  spending line, category doughnut) — no extra metrics.
- **Financial Health Score**: 0–100, blending savings rate, expense-to-
  income ratio, and cash buffer. Green ≥70, Yellow 40–69, Red <40 (or forced
  Red if the balance is projected to hit zero before the next salary).
- **Data engine**: column auto-detection, cleaning, classification, and
  predictions are the same proven pipeline used elsewhere in this project
  family — verified end-to-end against the real 150-customer, 38k-row
  `saudi_transactions_synthetic.xlsx` dataset (columns `customer_id`,
  `transaction_datetime`, `merchant_name`, `amount_sar`, `transaction_type`,
  `category`).
- **A flag worth knowing**: I can't verify that `minimax-m3:cloud` is a
  model you can actually pull — I don't have a way to check Ollama's current
  model library from here. The code treats the name as a configurable
  string and fails gracefully with a clear message if it isn't available,
  but confirm `ollama pull minimax-m3:cloud` works on your machine before
  you rely on it; if not, swap in whatever model you have in `MODEL_NAME`.
- **Session storage**: one active dataset at a time, in memory — simple by
  design. Swap in a real session/database layer for multi-user use.
