"""
app.py

Flask backend for the AI Financial Banking Dashboard.

On startup, automatically loads the default dataset
(saudi_transactions_synthetic.xlsx) so the dashboard is usable immediately.
Users can also upload their own file, which replaces the active dataset.

Run with:
    ollama serve                        # in one terminal (if not already running)
    ollama pull minimax-m3:cloud         # once, if not already pulled
    python app.py                        # in another terminal
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

import ai
import excel_processor as ep
import predictor
from classifier import categorize_transactions

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
UPLOADS_DIR = PROJECT_ROOT / "uploads"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DEFAULT_DATASET_PATH = PROJECT_ROOT / "saudi_transactions_synthetic.xlsx"
UPLOADS_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
CORS(app)

FIXED_CATEGORIES = {"rent", "bills", "utilities & bills", "telecom", "salary", "transfer", "cash withdrawal"}

# Mirrors frontend/translations.js CATEGORY_TRANSLATIONS.ar — keeps category
# names in backend-generated sentences (insights, recommendations, what-if
# labels) consistent with what the dashboard already shows in Arabic.
CATEGORY_AR = {
    "groceries": "البقالة",
    "restaurants & cafes": "المطاعم والمقاهي",
    "restaurants": "المطاعم",
    "dining": "المطاعم",
    "shopping": "التسوق",
    "transportation": "المواصلات",
    "transport": "المواصلات",
    "fuel": "الوقود",
    "bills": "الفواتير",
    "utilities & bills": "الفواتير والمرافق",
    "telecom": "الاتصالات",
    "entertainment": "الترفيه",
    "subscriptions": "الاشتراكات",
    "healthcare": "الرعاية الصحية",
    "health & pharmacy": "الصحة والصيدلية",
    "rent": "الإيجار",
    "salary": "الراتب",
    "transfer": "التحويلات",
    "cash withdrawal": "سحب نقدي",
    "travel": "السفر",
    "other": "أخرى",
}


def _cat_label(category: str, lang: str) -> str:
    if lang == "ar":
        return CATEGORY_AR.get(category.lower(), category)
    return category


def _fmt_sar(amount: float, lang: str) -> str:
    num = f"{amount:,.0f}"
    return f"{num} ريال" if lang == "ar" else f"{num} SAR"


# ---------------------------------------------------------------------------
# In-memory session store — one active dataset at a time.
# ---------------------------------------------------------------------------
class Store:
    def __init__(self):
        self.dataset_name: str | None = None
        self.raw_df = None
        self.customers: dict = {}
        self.quality_report: dict | None = None

    @property
    def loaded(self) -> bool:
        return self.raw_df is not None


store = Store()


def _load_dataset(path: Path, display_name: str):
    clean_df, report, mapping = ep.load_and_clean(str(path))
    store.dataset_name = display_name
    store.raw_df = clean_df
    store.customers = ep.split_by_customer(clean_df)
    store.quality_report = report.to_dict()


def _try_load_default_dataset():
    if DEFAULT_DATASET_PATH.exists():
        try:
            _load_dataset(DEFAULT_DATASET_PATH, DEFAULT_DATASET_PATH.name)
            print(f"[startup] Loaded default dataset: {DEFAULT_DATASET_PATH.name} "
                  f"({len(store.customers)} customers)")
        except Exception as e:  # noqa: BLE001 — don't crash the server over a bad default file
            print(f"[startup] Could not load default dataset: {e}")
    else:
        print(f"[startup] Default dataset not found at {DEFAULT_DATASET_PATH}. "
              "Waiting for a manual upload.")


_try_load_default_dataset()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def error(message: str, status: int = 400):
    return jsonify({"detail": message}), status


def require_upload():
    if not store.loaded:
        return error("No dataset loaded yet. Upload a file to get started.", 400)
    return None


def get_customer_df(customer_id: str):
    if customer_id not in store.customers:
        return None
    df = ep.prepare_customer_df(store.customers[customer_id])
    df = categorize_transactions(df, cache_key=customer_id)
    return df


def generate_recommendations(monthly_income, monthly_expenses, cat_totals, preds, lang: str = "en") -> list[str]:
    candidates: list[tuple[int, str]] = []
    ar = lang == "ar"

    if preds["days_until_zero_balance"] is not None and preds["days_until_zero_balance"] <= preds["days_until_next_salary"]:
        days = preds["days_until_zero_balance"]
        text = (f"قد ينخفض رصيدك قبل موعد راتبك القادم — خلال حوالي {days} يومًا من الآن."
                if ar else
                f"Your balance may become low before payday — around {days} days from now.")
        candidates.append((0, text))

    discretionary = cat_totals[~cat_totals.index.str.lower().isin(FIXED_CATEGORIES)]
    reducible = discretionary if not discretionary.empty else cat_totals
    if not reducible.empty:
        top_cat, top_amt = reducible.index[0], reducible.iloc[0]
        saved = _fmt_sar(top_amt * 0.15, lang)
        cat_label = _cat_label(top_cat, lang)
        text = (f"قلّص إنفاقك على {cat_label} بنسبة 15% تقريبًا لتوفير حوالي {saved}."
                if ar else
                f"Reduce {cat_label.lower()} spending by about 15% to free up roughly {saved}.")
        candidates.append((1, text))

    expense_ratio = monthly_expenses / monthly_income if monthly_income else 1
    if expense_ratio > 0.9:
        text = "مصروفاتك قريبة جدًا من دخلك هذا الشهر." if ar else "Your expenses are very close to your income this month."
        candidates.append((0, text))
    if preds["financial_health_score"] < 40:
        text = ("درجة صحتك المالية منخفضة حاليًا — بناء احتياطي نقدي بسيط سيساعدك."
                if ar else
                "Your financial health score is low right now — building a small cash buffer would help.")
        candidates.append((0, text))

    limit = _fmt_sar(preds["safe_daily_spending_limit"], lang)
    text = (f"الحد الآمن للإنفاق اليومي حتى راتبك القادم: حوالي {limit}/يوم."
            if ar else
            f"Safe daily spending limit until your next salary: about {limit}/day.")
    candidates.append((4, text))

    candidates.sort(key=lambda c: c[0])
    seen, result = set(), []
    for _, text in candidates:
        if text not in seen:
            result.append(text)
            seen.add(text)
        if len(result) == 3:
            break
    return result


def compute_full_context(customer_id: str, lang: str = "en") -> dict:
    """Full internal financial picture — used for both the dashboard API and AI context."""
    df = get_customer_df(customer_id)
    income = df[df["is_income"]]
    expenses = df[df["is_expense"]]

    last_month = df["year_month"].max()
    monthly_income = float(income[income["year_month"] == last_month]["amount"].sum())
    monthly_expenses = float(expenses[expenses["year_month"] == last_month]["amount"].abs().sum())
    current_balance = float(df.sort_values("date")["computed_balance"].iloc[-1])
    savings = monthly_income - monthly_expenses

    cat_totals = expenses.groupby("category")["amount"].sum().abs().sort_values(ascending=False)
    top_categories = [{"category": cat, "amount": float(amt)} for cat, amt in cat_totals.head(5).items()]

    preds = predictor.run_predictions(df, current_balance, monthly_income, monthly_expenses)
    recommendations = generate_recommendations(monthly_income, monthly_expenses, cat_totals, preds, lang)

    return {
        "customer_id": customer_id,
        "current_balance": round(current_balance, 2),
        "monthly_income": round(monthly_income, 2),
        "monthly_expenses": round(monthly_expenses, 2),
        "monthly_savings": round(savings, 2),
        "financial_health_score": preds["financial_health_score"],
        "risk_level": preds["risk_level"],
        "balance_month_end": preds["balance_month_end"],
        "daily_burn_rate": preds["daily_burn_rate"],
        "safe_daily_spending_limit": preds["safe_daily_spending_limit"],
        "days_until_zero_balance": preds["days_until_zero_balance"],
        "days_until_next_salary": preds["days_until_next_salary"],
        "top_categories": top_categories,
        "recommendations": recommendations,
    }


def _eom_confidence_and_trend(df, current_balance: float, balance_month_end: float) -> tuple[str, str, str]:
    """
    Derives a simple confidence label + trend arrow + color for the
    Expected End-of-Month Balance card from data already on hand.
    Pure aggregation over existing columns — no new prediction logic.
    """
    daily = df.groupby(df["date"].dt.date)["amount"].sum()
    if len(daily) >= 5 and daily.mean() not in (0, None):
        cv = abs(float(daily.std() / daily.mean())) if not pd.isna(daily.std()) else 999
    else:
        cv = 999
    confidence = "high" if cv < 1.2 else ("medium" if cv < 2.5 else "low")

    diff = balance_month_end - current_balance
    if balance_month_end < 0:
        color = "red"
    elif diff < 0 and balance_month_end < current_balance * 0.5:
        color = "yellow"
    else:
        color = "green"
    trend = "up" if diff > 1 else ("down" if diff < -1 else "flat")
    return confidence, trend, color


def public_dashboard_fields(ctx: dict, df=None) -> dict:
    """The original 5 headline numbers, plus already-computed fields the
    new dashboard cards need (balance projection, burn rate, top categories,
    recommendations) — nothing here is a new calculation, it was already
    being computed in compute_full_context and simply wasn't returned."""
    fields = {
        "customer_id": ctx["customer_id"],
        "current_balance": ctx["current_balance"],
        "monthly_income": ctx["monthly_income"],
        "monthly_expenses": ctx["monthly_expenses"],
        "monthly_savings": ctx["monthly_savings"],
        "financial_health_score": ctx["financial_health_score"],
        "risk_level": ctx["risk_level"],
        "balance_month_end": ctx["balance_month_end"],
        "daily_burn_rate": ctx["daily_burn_rate"],
        "safe_daily_spending_limit": ctx["safe_daily_spending_limit"],
        "days_until_zero_balance": ctx["days_until_zero_balance"],
        "days_until_next_salary": ctx["days_until_next_salary"],
        "top_categories": ctx["top_categories"],
        "recommendations": ctx["recommendations"],
    }
    if df is not None:
        confidence, trend, color = _eom_confidence_and_trend(df, ctx["current_balance"], ctx["balance_month_end"])
        fields["eom_confidence"] = confidence
        fields["eom_trend"] = trend
        fields["eom_color"] = color
    return fields


# ---------------------------------------------------------------------------
# Routes — frontend
# ---------------------------------------------------------------------------
@app.route("/")
def serve_index():
    return send_from_directory(str(FRONTEND_DIR), "index.html")


# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------
@app.route("/api/status", methods=["GET"])
def status():
    """Tells the frontend whether data is already loaded (e.g. the auto-loaded default)."""
    return jsonify({
        "loaded": store.loaded,
        "dataset_name": store.dataset_name,
        "customers": list(store.customers.keys()) if store.loaded else [],
        "data_quality": store.quality_report,
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify(ai.check_ollama_health())


@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return error("No file was included in the request.")
    file = request.files["file"]
    if not file.filename:
        return error("No file selected.")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".xlsx", ".xls", ".csv"):
        return error("Please upload a .xlsx, .xls, or .csv file.")

    upload_id = uuid.uuid4().hex[:10]
    dest = UPLOADS_DIR / f"{upload_id}{suffix}"
    file.save(str(dest))

    try:
        _load_dataset(dest, file.filename)
    except (ValueError, FileNotFoundError) as e:
        return error(str(e))

    return jsonify({
        "dataset_name": store.dataset_name,
        "customers": list(store.customers.keys()),
        "data_quality": store.quality_report,
    })


@app.route("/api/customers", methods=["GET"])
def get_customers():
    err = require_upload()
    if err:
        return err
    return jsonify({"customers": list(store.customers.keys())})


@app.route("/api/dashboard/<customer_id>", methods=["GET"])
def get_dashboard(customer_id):
    err = require_upload()
    if err:
        return err
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)
    lang = request.args.get("lang", "en")
    ctx = compute_full_context(customer_id, lang)
    df = get_customer_df(customer_id)
    return jsonify(public_dashboard_fields(ctx, df))


@app.route("/api/charts/<customer_id>", methods=["GET"])
def get_charts(customer_id):
    """Exactly the two charts required: monthly spending (line) and category breakdown (doughnut)."""
    err = require_upload()
    if err:
        return err
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)

    df = get_customer_df(customer_id)
    expenses = df[df["is_expense"]]

    monthly_spending = (
        expenses.groupby("year_month")["amount"].sum().abs().sort_index()
    )
    monthly_spending_data = [{"month": m, "amount": float(a)} for m, a in monthly_spending.items()]

    category_totals = expenses.groupby("category")["amount"].sum().abs().sort_values(ascending=False)
    category_data = [{"category": c, "amount": float(a)} for c, a in category_totals.items()]

    return jsonify({
        "customer_id": customer_id,
        "monthly_spending": monthly_spending_data,
        "category_breakdown": category_data,
    })


@app.route("/api/transactions/<customer_id>", methods=["GET"])
def get_transactions(customer_id):
    """Recent transactions list — needed by the Recent Transactions card.
    Reuses the same categorized dataframe every other endpoint uses."""
    err = require_upload()
    if err:
        return err
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)

    limit = request.args.get("limit", default=25, type=int)
    df = get_customer_df(customer_id).sort_values("date", ascending=False).head(max(1, min(limit, 100)))
    transactions = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "description": row["description"],
            "category": row["category"],
            "amount": round(float(row["amount"]), 2),
            "is_income": bool(row["is_income"]),
        }
        for _, row in df.iterrows()
    ]
    return jsonify({"customer_id": customer_id, "transactions": transactions})


# ---------------------------------------------------------------------------
# AI Insights — descriptive analytics only (month-over-month category deltas,
# weekend vs weekday spend, discretionary share, bill stability). No new
# prediction logic; just pandas aggregation over the existing dataframe.
# ---------------------------------------------------------------------------
def compute_insights(df, lang: str = "en") -> list[dict]:
    insights: list[dict] = []
    ar = lang == "ar"
    months = sorted(df["year_month"].unique())

    if len(months) >= 2:
        last, prev = months[-1], months[-2]
        last_cat = df[(df["year_month"] == last) & df["is_expense"]].groupby("category")["amount"].sum().abs()
        prev_cat = df[(df["year_month"] == prev) & df["is_expense"]].groupby("category")["amount"].sum().abs()
        for cat, last_amt in last_cat.items():
            prev_amt = float(prev_cat.get(cat, 0))
            if prev_amt > 50:
                pct = (last_amt - prev_amt) / prev_amt * 100
                if abs(pct) >= 12:
                    cat_label = _cat_label(cat, lang)
                    text = (f"أنفقت {abs(pct):.0f}% {'أكثر' if pct > 0 else 'أقل'} على {cat_label} هذا الشهر مقارنة بالشهر الماضي."
                            if ar else
                            f"You spent {abs(pct):.0f}% {'more' if pct > 0 else 'less'} on {cat_label.lower()} this month than last month.")
                    insights.append({"text": text, "magnitude": abs(pct), "trend": "up" if pct > 0 else "down"})

    expenses = df[df["is_expense"]]
    if not expenses.empty:
        weekend = expenses[expenses["is_weekend"]]
        weekday = expenses[~expenses["is_weekend"]]
        weekend_days = weekend["date"].dt.date.nunique()
        weekday_days = weekday["date"].dt.date.nunique()
        if weekend_days and weekday_days:
            weekend_avg = weekend["amount"].abs().sum() / weekend_days
            weekday_avg = weekday["amount"].abs().sum() / weekday_days
            if weekday_avg > 0:
                diff_pct = (weekend_avg - weekday_avg) / weekday_avg * 100
                if abs(diff_pct) >= 15:
                    text = (f"إنفاقك اليومي {'أعلى' if diff_pct > 0 else 'أقل'} بنسبة {abs(diff_pct):.0f}% في عطلة نهاية الأسبوع مقارنة بأيام الأسبوع."
                            if ar else
                            f"Your daily spending is {abs(diff_pct):.0f}% {'higher' if diff_pct > 0 else 'lower'} on weekends than on weekdays.")
                    insights.append({"text": text, "magnitude": abs(diff_pct) * 0.6, "trend": "up" if diff_pct > 0 else "down"})

        total_exp = expenses["amount"].abs().sum()
        cat_totals = expenses.groupby("category")["amount"].sum().abs()
        discretionary = cat_totals[~cat_totals.index.str.lower().isin(FIXED_CATEGORIES)]
        if total_exp > 0 and not discretionary.empty:
            top_cat = discretionary.idxmax()
            share = float(discretionary.max() / total_exp * 100)
            if share >= 25:
                cat_label = _cat_label(top_cat, lang)
                text = (f"يشكّل {cat_label} حوالي {share:.0f}% من إجمالي إنفاقك."
                        if ar else
                        f"{cat_label} accounts for about {share:.0f}% of your total spending.")
                insights.append({"text": text, "magnitude": share * 0.7, "trend": "flat"})

    bills = df[df["is_expense"] & df["category"].str.lower().isin(FIXED_CATEGORIES)]
    if not bills.empty:
        by_month = bills.groupby("year_month")["amount"].sum().abs()
        if len(by_month) >= 2 and by_month.mean() > 0:
            cv = float(by_month.std() / by_month.mean())
            if cv < 0.12:
                text = "فواتيرك مستقرة ويمكن التنبؤ بها كل شهر." if ar else "Your bills stay stable and predictable every month."
                insights.append({"text": text, "magnitude": 8, "trend": "flat"})

    insights.sort(key=lambda i: i["magnitude"], reverse=True)
    return insights[:3]


@app.route("/api/insights/<customer_id>", methods=["GET"])
def get_insights(customer_id):
    err = require_upload()
    if err:
        return err
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)
    lang = request.args.get("lang", "en")
    df = get_customer_df(customer_id)
    return jsonify({"customer_id": customer_id, "insights": compute_insights(df, lang)})


# ---------------------------------------------------------------------------
# What Happens If — deterministic scenario simulator. Parses a handful of
# common phrasings into an income/expense/balance adjustment, then re-runs
# the SAME unmodified predictor.run_predictions() used everywhere else with
# the adjusted numbers. No changes to predictor.py.
# ---------------------------------------------------------------------------
ITEM_PRICE_GUESS = {
    "laptop": 3500, "phone": 3000, "iphone": 4200, "car": 60000,
    "furniture": 2500, "tv": 2200, "trip": 4000, "vacation": 5000,
}


def _extract_number(text: str):
    m = re.search(r"(\d[\d,]*\.?\d*)\s*%?", text)
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


ITEM_NAME_AR = {
    "laptop": "لابتوب", "phone": "هاتف", "iphone": "آيفون", "car": "سيارة",
    "furniture": "أثاث", "tv": "تلفاز", "trip": "رحلة", "vacation": "إجازة",
}


def parse_scenario(text: str, ctx: dict, cat_totals, lang: str = "en") -> dict | None:
    lower = text.lower()
    ar = lang == "ar"

    m = (re.search(r"bonus.*?(\d[\d,]*\.?\d*)", lower)
         or re.search(r"(receive|get|gift).{0,15}?(\d[\d,]*\.?\d*)", lower)
         or re.search(r"مكافأة.{0,15}?(\d[\d,]*\.?\d*)", lower)
         or re.search(r"(حصلت على|استلمت).{0,15}?(\d[\d,]*\.?\d*)", lower))
    if m:
        amt = _extract_number(m.group(0))
        if amt:
            label = f"مكافأة لمرة واحدة بقيمة {amt:,.0f} ريال" if ar else f"a one-time {amt:,.0f} SAR bonus"
            return {"kind": "one_time_income", "amount": amt, "label": label}

    m = (re.search(r"rent.{0,20}(increase|go up|rise).{0,10}?(\d+\.?\d*)\s*%", lower)
         or re.search(r"(إيجار|الإيجار).{0,20}(زاد|ارتفع|زيادة).{0,10}?(\d+\.?\d*)\s*%", lower)
         or re.search(r"(زاد|ارتفع|زيادة).{0,20}(إيجار|الإيجار).{0,10}?(\d+\.?\d*)\s*%", lower))
    if m:
        pct = _extract_number(m.group(0))
        rent_amt = 0.0
        for cat, amt in cat_totals.items():
            if "rent" in cat.lower():
                rent_amt = amt
                break
        delta = rent_amt * (pct / 100) if rent_amt else ctx["monthly_expenses"] * 0.15 * (pct / 100)
        label = f"زيادة الإيجار بنسبة {pct:.0f}%" if ar else f"rent increasing {pct:.0f}%"
        return {"kind": "expense_delta", "amount": delta, "label": label}

    m = (re.search(r"save.{0,15}?(\d+\.?\d*)\s*%.{0,15}salary", lower)
         or re.search(r"save.{0,15}?(\d+\.?\d*)\s*%.{0,15}income", lower)
         or re.search(r"ادخار.{0,15}?(\d+\.?\d*)\s*%.{0,15}(راتب|دخل)", lower))
    if m:
        pct = _extract_number(m.group(0))
        delta = ctx["monthly_income"] * (pct / 100)
        label = f"ادخار {pct:.0f}% من راتبك" if ar else f"saving {pct:.0f}% of your salary"
        return {"kind": "expense_delta", "amount": -delta, "label": label}

    m = (re.search(r"spend.{0,20}?(\d[\d,]*\.?\d*).{0,10}(less|more)", lower)
         or re.search(r"أنفق.{0,20}?(\d[\d,]*\.?\d*).{0,10}(أقل|أكثر)", lower))
    if m:
        amt = _extract_number(m.group(0))
        sign = -1 if ("less" in m.group(0) or "أقل" in m.group(0)) else 1
        if ar:
            label = f"إنفاق {amt:,.0f} ريال {'أقل' if sign < 0 else 'أكثر'} شهريًا"
        else:
            label = f"spending {amt:,.0f} SAR {'less' if sign < 0 else 'more'} per month"
        return {"kind": "expense_delta", "amount": sign * amt, "label": label}

    m = (re.search(r"income.{0,15}(increase|rise|go up).{0,10}?(\d+\.?\d*)\s*%", lower)
         or re.search(r"salary.{0,15}(increase|rise|go up).{0,10}?(\d+\.?\d*)\s*%", lower)
         or re.search(r"(دخل|راتب).{0,15}(زاد|ارتفع|زيادة).{0,10}?(\d+\.?\d*)\s*%", lower)
         or re.search(r"(زاد|ارتفع|زيادة).{0,15}(دخل|راتب).{0,10}?(\d+\.?\d*)\s*%", lower))
    if m:
        pct = _extract_number(m.group(0))
        label = f"زيادة الدخل بنسبة {pct:.0f}%" if ar else f"income increasing {pct:.0f}%"
        return {"kind": "income_delta", "amount": ctx["monthly_income"] * (pct / 100), "label": label}

    m = (re.search(r"buy.{0,25}?(\d[\d,]*\.?\d*)", lower)
         or re.search(r"(شراء|أشتري).{0,25}?(\d[\d,]*\.?\d*)", lower))
    if m:
        amt = _extract_number(m.group(0))
        label = f"شراء بقيمة {amt:,.0f} ريال" if ar else f"a {amt:,.0f} SAR purchase"
        return {"kind": "one_time_expense", "amount": amt, "label": label}

    if "buy" in lower or "purchase" in lower or "شراء" in lower or "أشتري" in lower:
        for item, amt in ITEM_PRICE_GUESS.items():
            item_ar = ITEM_NAME_AR.get(item, item)
            if item in lower or item_ar in lower:
                if ar:
                    label = f"شراء {item_ar} (بافتراض حوالي {amt:,.0f} ريال)"
                else:
                    label = f"buying a {item} (assuming about {amt:,.0f} SAR)"
                return {"kind": "one_time_expense", "amount": amt, "label": label}

    return None


@app.route("/api/whatif/<customer_id>", methods=["POST"])
def post_whatif(customer_id):
    err = require_upload()
    if err:
        return err
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)

    body = request.get_json(silent=True) or {}
    scenario = (body.get("scenario") or "").strip()
    language = body.get("language", "en")
    if not scenario:
        return error("A 'scenario' description is required.")

    ctx = compute_full_context(customer_id, language)
    df = get_customer_df(customer_id)
    expenses = df[df["is_expense"]]
    cat_totals = expenses.groupby("category")["amount"].sum().abs().sort_values(ascending=False)

    adjustment = parse_scenario(scenario, ctx, cat_totals, language)
    if adjustment is None:
        msg = ("لم أتمكن من فهم هذا السيناريو. جرّب شيئًا مثل 'أنفقت 500 ريال أقل كل شهر' "
               "أو 'ماذا لو حصلت على مكافأة 3000 ريال؟'"
               if language == "ar" else
               "Couldn't understand that scenario. Try something like 'I spend 500 SAR less every month' "
               "or 'What if I receive a bonus of 3000 SAR?'")
        return error(msg)

    new_balance = ctx["current_balance"]
    new_income = ctx["monthly_income"]
    new_expenses = ctx["monthly_expenses"]

    if adjustment["kind"] == "one_time_income":
        new_balance += adjustment["amount"]
    elif adjustment["kind"] == "one_time_expense":
        new_balance -= adjustment["amount"]
    elif adjustment["kind"] == "expense_delta":
        new_expenses = max(0.0, new_expenses + adjustment["amount"])
    elif adjustment["kind"] == "income_delta":
        new_income = max(0.0, new_income + adjustment["amount"])

    new_preds = predictor.run_predictions(df, new_balance, new_income, new_expenses)
    baseline_savings = ctx["monthly_savings"]
    new_savings = new_income - new_expenses

    projected_month_end = new_preds["balance_month_end"]
    if adjustment["kind"] in ("expense_delta", "income_delta"):
        # The trend inside run_predictions comes from historical daily flow, not
        # from the adjusted monthly totals, so fold the recurring change in directly.
        projected_month_end += (new_income - ctx["monthly_income"]) - (new_expenses - ctx["monthly_expenses"])
        projected_month_end = round(projected_month_end, 2)

    score_delta = new_preds["financial_health_score"] - ctx["financial_health_score"]
    balance_delta = projected_month_end - ctx["balance_month_end"]
    if balance_delta >= 0 and score_delta >= 0:
        verdict = "improves"
    elif balance_delta <= 0 and score_delta <= 0:
        verdict = "worsens"
    else:
        verdict = "mixed"

    return jsonify({
        "customer_id": customer_id,
        "scenario": scenario,
        "assumption": adjustment["label"],
        "baseline": {
            "balance_month_end": ctx["balance_month_end"],
            "monthly_savings": round(baseline_savings, 2),
            "financial_health_score": ctx["financial_health_score"],
            "risk_level": ctx["risk_level"],
        },
        "projected": {
            "balance_month_end": projected_month_end,
            "monthly_savings": round(new_savings, 2),
            "financial_health_score": new_preds["financial_health_score"],
            "risk_level": new_preds["risk_level"],
        },
        "savings_difference": round(new_savings - baseline_savings, 2),
        "verdict": verdict,
    })


@app.route("/api/chat", methods=["POST"])
def post_chat():
    err = require_upload()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    customer_id, message = body.get("customer_id"), body.get("message")
    language = body.get("language", "en")
    if not customer_id or not message:
        return error("Both 'customer_id' and 'message' are required.")
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)

    ctx = compute_full_context(customer_id)
    try:
        reply = ai.chat(customer_id, ctx, message, language)
    except ai.OllamaError as e:
        return error(str(e), 502)
    return jsonify({"reply": reply})


@app.route("/api/goal", methods=["POST"])
def post_goal():
    err = require_upload()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    customer_id, message = body.get("customer_id"), body.get("message")
    language = body.get("language", "en")
    if not customer_id or not message:
        return error("Both 'customer_id' and 'message' are required.")
    if customer_id not in store.customers:
        return error(f"Customer '{customer_id}' not found.", 404)

    ctx = compute_full_context(customer_id)
    try:
        extracted = ai.extract_savings_goal(message, language)
        target_amount, target_months = extracted.get("target_amount"), extracted.get("target_months")
        if not target_amount or not target_months:
            msg = ("لم أتمكن من فهم الهدف. جرّب صياغة مثل 'أريد ادخار 4000 ريال خلال 4 أشهر'."
                   if language == "ar" else
                   "Couldn't understand the goal. Try phrasing like 'save 4000 SAR in 4 months'.")
            return error(msg)

        analysis = ai.analyze_savings_goal(
            target_amount, target_months, ctx["monthly_income"], ctx["monthly_expenses"]
        )
        explanation = ai.explain_savings_goal(customer_id, ctx, analysis, language)
    except ai.OllamaError as e:
        return error(str(e), 502)

    return jsonify({"analysis": analysis, "explanation": explanation})


@app.route("/api/chat/reset", methods=["POST"])
def reset_chat():
    """Clears conversation history for a customer (e.g. when switching customers)."""
    body = request.get_json(silent=True) or {}
    customer_id = body.get("customer_id")
    if customer_id:
        ai.conversations.reset(customer_id)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)