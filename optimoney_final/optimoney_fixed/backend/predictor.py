"""
predictor.py

Feature 4 — Predictive Financial Engine.

All figures a non-technical user can act on: burn rate, projected balance,
expected zero-balance date, a safe daily spending limit, and a single
0-100 Financial Health Score mapped to Green/Yellow/Red.
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def _daily_net_flow(df: pd.DataFrame) -> pd.Series:
    daily = df.groupby(df["date"].dt.date)["amount"].sum()
    daily.index = pd.to_datetime(daily.index)
    return daily.sort_index()


def average_daily_burn_rate(df: pd.DataFrame) -> float:
    """Average daily spend (positive number), based on expenses only."""
    expenses = df[df["is_expense"]]
    if expenses.empty:
        return 0.0
    span_days = max((df["date"].max() - df["date"].min()).days, 1)
    return float(expenses["amount"].abs().sum() / span_days)


def _fit_daily_trend(daily: pd.Series) -> tuple[float, float]:
    x = np.arange(len(daily)).reshape(-1, 1)
    y = daily.values
    model = LinearRegression().fit(x, y)
    return float(model.coef_[0]), float(model.intercept_)


def project_balance(df: pd.DataFrame, current_balance: float, days_ahead: int = 45) -> pd.DataFrame:
    """Daily balance projection for the next `days_ahead` days."""
    daily = _daily_net_flow(df)
    last_date = df["date"].max()

    if len(daily) >= 10:
        slope, intercept = _fit_daily_trend(daily)
        trend_flow = slope * len(daily) + intercept
        recent_avg = daily.tail(30).mean()
        avg_daily_flow = 0.5 * trend_flow + 0.5 * recent_avg
    else:
        avg_daily_flow = daily.mean() if len(daily) else 0.0

    future_dates = [last_date + timedelta(days=i) for i in range(1, days_ahead + 1)]
    predicted = [current_balance + avg_daily_flow * i for i in range(1, days_ahead + 1)]
    return pd.DataFrame({"date": future_dates, "predicted_balance": predicted})


def expected_zero_balance_date(forecast: pd.DataFrame):
    zero_cross = forecast[forecast["predicted_balance"] <= 0]
    if zero_cross.empty:
        return None, None
    row = zero_cross.iloc[0]
    days_from_now = int((row["date"] - (forecast["date"].iloc[0] - timedelta(days=1))).days)
    return row["date"], days_from_now


def estimate_salary_day(df: pd.DataFrame) -> int | None:
    income_tx = df[df["is_income"] & (df["amount"] > df["amount"].quantile(0.75))]
    if income_tx.empty:
        return None
    return int(income_tx["date"].dt.day.median())


def days_until_next_salary(df: pd.DataFrame) -> int:
    """Estimate days from the last transaction date until the next expected salary."""
    salary_day = estimate_salary_day(df)
    last_date = df["date"].max()
    if salary_day is None:
        return 30  # fallback assumption: monthly cycle
    if last_date.day < salary_day:
        next_salary = last_date.replace(day=min(salary_day, 28))
    else:
        next_month = (last_date + pd.offsets.MonthBegin(1))
        next_salary = next_month.replace(day=min(salary_day, 28))
    return max(int((next_salary - last_date).days), 1)


def safe_daily_spending_limit(current_balance: float, days_until_salary: int, reserve_ratio: float = 0.1) -> float:
    """
    How much the user can safely spend per day without risking running out
    before their next salary, keeping a small reserve buffer.
    """
    reserve = current_balance * reserve_ratio
    spendable = max(current_balance - reserve, 0)
    return float(spendable / max(days_until_salary, 1))


def financial_health_score(
    savings_rate: float,
    expense_ratio: float,
    buffer_days: float,
) -> int:
    """
    0-100 score. Weighted from three signals a non-technical user
    intuitively cares about: are you saving, are you overspending relative
    to income, and do you have a cash buffer.
    """
    savings_component = np.clip(savings_rate, 0, 0.4) / 0.4 * 40

    if expense_ratio <= 0.5:
        expense_component = 30.0
    elif expense_ratio <= 0.85:
        expense_component = 30 - (expense_ratio - 0.5) / 0.35 * 20  # taper 30 -> 10
    else:
        expense_component = max(0.0, 10 - (expense_ratio - 0.85) * 40)

    buffer_component = np.clip(buffer_days, 0, 30) / 30 * 30

    score = savings_component + expense_component + buffer_component
    return int(round(np.clip(score, 0, 100)))


def risk_level_from_score(score: int, will_run_out_before_salary: bool) -> str:
    if will_run_out_before_salary or score < 40:
        return "RED"
    if score < 70:
        return "YELLOW"
    return "GREEN"


def run_predictions(df: pd.DataFrame, current_balance: float, monthly_income: float, monthly_expenses: float) -> dict:
    """Single entry point computing everything Feature 4 needs."""
    burn_rate = average_daily_burn_rate(df)
    forecast = project_balance(df, current_balance)
    zero_date, days_to_zero = expected_zero_balance_date(forecast)
    days_to_salary = days_until_next_salary(df)
    safe_limit = safe_daily_spending_limit(current_balance, days_to_salary)

    savings_rate = (monthly_income - monthly_expenses) / monthly_income if monthly_income > 0 else 0.0
    expense_ratio = monthly_expenses / monthly_income if monthly_income > 0 else 1.0
    buffer_days = current_balance / burn_rate if burn_rate > 0 else 30.0

    score = financial_health_score(savings_rate, expense_ratio, buffer_days)
    will_run_out = days_to_zero is not None and days_to_zero <= days_to_salary
    risk = risk_level_from_score(score, will_run_out)

    return {
        "daily_burn_rate": round(burn_rate, 2),
        "projected_balance_curve": forecast,
        "expected_zero_balance_date": zero_date.strftime("%Y-%m-%d") if zero_date is not None else None,
        "days_until_zero_balance": days_to_zero,
        "days_until_next_salary": days_to_salary,
        "safe_daily_spending_limit": round(safe_limit, 2),
        "financial_health_score": score,
        "risk_level": risk,
        "balance_month_end": round(float(forecast.iloc[min(29, len(forecast) - 1)]["predicted_balance"]), 2),
    }
