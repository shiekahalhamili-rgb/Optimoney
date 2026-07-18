"""
ai.py

AI Financial Assistant — powered by a local model served through Ollama,
using the official `ollama` Python package. No cloud AI service is used.

Conversation history is kept per customer so follow-up questions work
naturally within a session. The system prompt (financial context +
language) is rebuilt fresh on every turn and placed at the front of the
message list, so switching language or the underlying numbers changing
takes effect immediately without losing the conversation itself.
"""

from __future__ import annotations

import json
import re

import numpy as np
import ollama

MODEL_NAME = "minimax-m3:cloud"

MAX_HISTORY_MESSAGES = 20  # user+assistant turns kept per customer, oldest trimmed first

SYSTEM_PROMPT_TEMPLATES = {
    "en": """You are an experienced, professional Saudi banking financial advisor speaking with a customer
through their bank's digital app. The customer may have no financial background.

Rules:
- Use only the financial data provided below. Never invent numbers.
- Speak in plain, everyday language. Avoid technical financial terminology.
- Be friendly, professional, and personalized — reference the customer's actual numbers.
- Keep answers concise and easy to understand.
- Respond ONLY in English.

{context}""",
    "ar": """أنت مستشار مالي مصرفي سعودي محترف وذو خبرة، تتحدث مع عميل عبر تطبيق البنك الرقمي.
قد لا يملك العميل خلفية مالية.

القواعد:
- استخدم فقط البيانات المالية الموضحة أدناه. لا تختلق أي أرقام أبدًا.
- تحدث بلغة بسيطة وواضحة. تجنب المصطلحات المالية التقنية.
- كن ودودًا ومحترفًا وشخصيًا — أشر إلى أرقام العميل الفعلية.
- اجعل الإجابات مختصرة وسهلة الفهم.
- أجب باللغة العربية فقط.

{context}""",
}


def _context_block(context: dict, language: str) -> str:
    top_categories = context.get("top_categories", [])
    top_cat_str = ", ".join(f"{c['category']} ({c['amount']:,.0f} SAR)" for c in top_categories) or "N/A"

    if language == "ar":
        return f"""بيانات العميل المالية:
- الرصيد الحالي: {context.get('current_balance'):,.0f} ريال
- الدخل الشهري: {context.get('monthly_income'):,.0f} ريال
- المصروفات الشهرية: {context.get('monthly_expenses'):,.0f} ريال
- المدخرات الشهرية: {context.get('monthly_savings'):,.0f} ريال
- أعلى فئات الإنفاق: {top_cat_str}
- درجة الصحة المالية: {context.get('financial_health_score')}/100
"""
    return f"""Customer financial context:
- Current balance: {context.get('current_balance'):,.0f} SAR
- Monthly income: {context.get('monthly_income'):,.0f} SAR
- Monthly expenses: {context.get('monthly_expenses'):,.0f} SAR
- Monthly savings: {context.get('monthly_savings'):,.0f} SAR
- Top spending categories: {top_cat_str}
- Financial health score: {context.get('financial_health_score')}/100
"""


def _build_system_message(context: dict, language: str) -> dict:
    language = language if language in SYSTEM_PROMPT_TEMPLATES else "en"
    template = SYSTEM_PROMPT_TEMPLATES[language]
    content = template.format(context=_context_block(context, language))
    return {"role": "system", "content": content}


class OllamaError(RuntimeError):
    """Raised when the local Ollama server can't be reached or the model is unavailable."""


def _run_chat(messages: list[dict]) -> dict:
    """
    Call the local Ollama server via the official `ollama` package and return
    the assistant's message dict (so callers can append it to history).
    """
    try:
        response = ollama.chat(model=MODEL_NAME, messages=messages)
    except ollama.ResponseError as e:
        if getattr(e, "status_code", None) == 404:
            raise OllamaError(
                f"Model '{MODEL_NAME}' is not installed locally. "
                f"Pull it first with: ollama pull {MODEL_NAME}"
            ) from e
        raise OllamaError(f"Ollama returned an error: {getattr(e, 'error', str(e))}") from e
    except ConnectionError as e:
        raise OllamaError(
            "Could not reach the local Ollama server. Make sure Ollama is running "
            "(`ollama serve`) and listening on its default port."
        ) from e
    except Exception as e:  # noqa: BLE001 — last-resort guard so the API never 500s uncaught
        raise OllamaError(f"Unexpected error while talking to Ollama: {e}") from e

    message = response["message"] if isinstance(response, dict) else response.message
    # Normalize to a plain dict regardless of whether the client returned a
    # dict or a typed ChatResponse/Message object.
    if not isinstance(message, dict):
        message = {"role": message.role, "content": message.content}
    return message


class ConversationStore:
    """Per-customer conversation history: list of user/assistant message dicts (no system message)."""

    def __init__(self):
        self._histories: dict[str, list[dict]] = {}

    def get(self, customer_id: str) -> list[dict]:
        return self._histories.setdefault(customer_id, [])

    def append_turn(self, customer_id: str, user_message: dict, assistant_message: dict):
        history = self.get(customer_id)
        history.append(user_message)
        history.append(assistant_message)
        if len(history) > MAX_HISTORY_MESSAGES:
            del history[: len(history) - MAX_HISTORY_MESSAGES]

    def reset(self, customer_id: str):
        self._histories[customer_id] = []


conversations = ConversationStore()


def chat(customer_id: str, context: dict, user_text: str, language: str = "en") -> str:
    """
    Answer a free-text question, with financial context + language injected
    as the system prompt, and prior turns from this session included so
    follow-up questions work naturally.
    """
    system_message = _build_system_message(context, language)
    user_message = {"role": "user", "content": user_text}

    messages = [system_message, *conversations.get(customer_id), user_message]
    assistant_message = _run_chat(messages)

    conversations.append_turn(customer_id, user_message, assistant_message)
    return assistant_message.get("content", "").strip()


def extract_savings_goal(user_text: str, language: str = "en") -> dict:
    """Parse free text like 'I want to save 4000 SAR in 4 months' into structured data."""
    instruction = (
        "Extract the savings goal from this message. Respond ONLY with raw JSON "
        '(no markdown, no explanation) in this exact shape: '
        '{"target_amount": <number or null>, "target_months": <number or null>}\n\n'
        f'Message: "{user_text}"'
    )
    messages = [
        {"role": "system", "content": "You extract structured data from text. Respond only with raw JSON."},
        {"role": "user", "content": instruction},
    ]
    try:
        assistant_message = _run_chat(messages)
        raw = assistant_message.get("content", "").strip()
        raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
        data = json.loads(raw)
        if data.get("target_amount") is None or data.get("target_months") is None:
            raise ValueError("incomplete")
    except Exception:
        data = _fallback_extract(user_text)
    return data


def _fallback_extract(text: str) -> dict:
    """Regex fallback if the model's JSON parsing fails or Ollama is unreachable."""
    amount_match = re.search(r"(\d[\d,]*)\s*(sar|riyal|ريال)?", text, re.IGNORECASE)
    months_match = re.search(r"(\d+)\s*(month|months|شهر|أشهر)", text, re.IGNORECASE)
    amount = float(amount_match.group(1).replace(",", "")) if amount_match else None
    months = int(months_match.group(1)) if months_match else None
    return {"target_amount": amount, "target_months": months}


def analyze_savings_goal(target_amount: float, target_months: float, monthly_income: float, monthly_expenses: float) -> dict:
    """Feasibility, required monthly/daily savings targets."""
    current_monthly_savings = monthly_income - monthly_expenses
    required_monthly = target_amount / target_months if target_months else 0
    required_daily = required_monthly / 30 if target_months else 0
    gap = required_monthly - current_monthly_savings

    if current_monthly_savings <= 0:
        feasible = False
        probability = 0.05
    else:
        ratio = current_monthly_savings / required_monthly if required_monthly else 1.0
        probability = max(0.05, min(0.95, ratio))
        feasible = ratio >= 0.9

    suggested_months = None
    if gap > 0 and current_monthly_savings > 0:
        suggested_months = int(np.ceil(target_amount / current_monthly_savings))

    return {
        "target_amount": target_amount,
        "target_months": target_months,
        "required_monthly_savings": round(required_monthly, 2),
        "required_daily_savings": round(required_daily, 2),
        "current_monthly_savings": round(current_monthly_savings, 2),
        "gap": round(gap, 2),
        "feasible": feasible,
        "success_probability": round(probability, 2),
        "suggested_months_if_unchanged": suggested_months,
    }


def explain_savings_goal(customer_id: str, context: dict, goal_analysis: dict, language: str = "en") -> str:
    """Have the model explain, in plain language, whether the goal is realistic."""
    if language == "ar":
        goal_block = f"""
هدف الادخار: {goal_analysis['target_amount']:,.0f} ريال خلال {goal_analysis['target_months']} أشهر.
المبلغ الشهري المطلوب: {goal_analysis['required_monthly_savings']:,.0f} ريال.
المبلغ اليومي المطلوب: {goal_analysis['required_daily_savings']:,.0f} ريال.
المدخرات الشهرية الحالية: {goal_analysis['current_monthly_savings']:,.0f} ريال.
الفجوة: {goal_analysis['gap']:,.0f} ريال شهريًا.
احتمالية النجاح التقديرية: {goal_analysis['success_probability']:.0%}.

اشرح للعميل بأسلوب ودود وبسيط ما إذا كان هذا الهدف واقعيًا بناءً على وضعه المالي،
واقترح تعديلاً أو اثنين إن لم يكن كذلك."""
    else:
        goal_block = f"""
Savings goal: {goal_analysis['target_amount']:,.0f} SAR in {goal_analysis['target_months']} months.
Required monthly savings: {goal_analysis['required_monthly_savings']:,.0f} SAR.
Required daily savings: {goal_analysis['required_daily_savings']:,.0f} SAR.
Current monthly savings: {goal_analysis['current_monthly_savings']:,.0f} SAR.
Gap: {goal_analysis['gap']:,.0f} SAR/month.
Estimated success probability: {goal_analysis['success_probability']:.0%}.

Explain to the customer, warmly and simply, whether this goal is realistic given their
situation, and suggest one or two concrete adjustments if it isn't."""

    system_message = _build_system_message(context, language)
    user_message = {"role": "user", "content": goal_block}
    messages = [system_message, *conversations.get(customer_id), user_message]

    assistant_message = _run_chat(messages)
    conversations.append_turn(customer_id, user_message, assistant_message)
    return assistant_message.get("content", "").strip()


def check_ollama_health() -> dict:
    """Used by GET /api/health to tell the frontend whether Ollama/the model are ready."""
    try:
        tags = ollama.list()
    except Exception:
        return {"ollama_running": False, "model_available": False, "model": MODEL_NAME}

    # The `ollama` package has returned both plain dicts and typed objects
    # across versions — handle either without caring which.
    raw_models = tags.get("models", []) if isinstance(tags, dict) else getattr(tags, "models", [])
    installed = []
    for m in raw_models:
        name = m.get("model") or m.get("name") if isinstance(m, dict) else getattr(m, "model", "")
        if name:
            installed.append(name.split(":")[0])

    target = MODEL_NAME.split(":")[0]
    return {"ollama_running": True, "model_available": target in installed, "model": MODEL_NAME}
