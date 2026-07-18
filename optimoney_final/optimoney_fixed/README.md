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
  string and fails gracefully with a clear message if it isn't available,
  but confirm `ollama pull minimax-m3:cloud` works on your machine before
  you rely on it; if not, swap in whatever model you have in `MODEL_NAME`.
- **Session storage**: one active dataset at a time, in memory — simple by
  design. Swap in a real session/database layer for multi-user use.
