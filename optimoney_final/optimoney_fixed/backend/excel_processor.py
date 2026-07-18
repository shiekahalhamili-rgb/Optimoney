"""
excel_processor.py

Handles uploaded Excel (.xlsx) / CSV transaction files:
- auto-detects columns (no fixed header names required)
- cleans data (missing values, invalid rows)
- splits transactions per customer
- computes a running balance per customer

Nothing here is Flask/FastAPI-specific — kept pure so it's easy to test
and reuse.
"""

from __future__ import annotations

import difflib
from pathlib import Path

import numpy as np
import pandas as pd

COLUMN_ALIASES: dict[str, list[str]] = {
    "customer_id": [
        "customer_id", "customerid", "customer", "customer name", "customername",
        "client_id", "client name", "account_id", "account holder", "name", "cust_id",
    ],
    "date": [
        "date", "transaction_date", "transaction_datetime", "txn_date",
        "posting_date", "value_date", "datetime",
    ],
    "description": [
        "description", "merchant_name", "narration", "details",
        "transaction_description", "memo", "remarks", "note",
    ],
    "amount": [
        "amount", "amount_sar", "transaction_amount", "value", "amt",
    ],
    "type": [
        "type", "transaction_type", "debit_credit", "dr_cr", "direction",
    ],
    "category": [
        "category", "transaction_category", "label", "class",
    ],
    "balance": [
        "balance", "running_balance", "account_balance",
    ],
}

REQUIRED_FIELDS = ["customer_id", "date", "description", "amount"]


class DataQualityReport:
    """Simple record of what happened while cleaning an uploaded file."""

    def __init__(self):
        self.total_rows = 0
        self.dropped_missing_required = 0
        self.dropped_invalid_amount = 0
        self.dropped_invalid_date = 0
        self.kept_rows = 0

    def to_dict(self) -> dict:
        return {
            "total_rows": self.total_rows,
            "dropped_missing_required": self.dropped_missing_required,
            "dropped_invalid_amount": self.dropped_invalid_amount,
            "dropped_invalid_date": self.dropped_invalid_date,
            "kept_rows": self.kept_rows,
        }


def _normalize(col: str) -> str:
    return col.strip().lower().replace("-", "_").replace(" ", "_")


def _match_columns(columns: list[str]) -> dict[str, str | None]:
    normalized = {_normalize(c): c for c in columns}
    mapping: dict[str, str | None] = {}

    for field, aliases in COLUMN_ALIASES.items():
        found = None
        norm_aliases = [_normalize(a) for a in aliases]

        for alias in norm_aliases:
            if alias in normalized:
                found = normalized[alias]
                break

        if found is None:
            close = difflib.get_close_matches(
                norm_aliases[0], list(normalized.keys()), n=1, cutoff=0.8
            )
            if close:
                found = normalized[close[0]]

        mapping[field] = found

    return mapping


def _read_raw(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported file type: {path.suffix}. Please upload .xlsx or .csv.")


def load_and_clean(file_path: str) -> tuple[pd.DataFrame, DataQualityReport, dict]:
    """
    Load an uploaded file, auto-detect its columns, and return a cleaned,
    normalized transactions dataframe plus a data-quality report.

    Returns: (clean_df, report, column_mapping)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    raw = _read_raw(path)
    raw.columns = [str(c) for c in raw.columns]
    mapping = _match_columns(list(raw.columns))

    missing = [f for f in REQUIRED_FIELDS if mapping.get(f) is None]
    if missing:
        raise ValueError(
            f"Could not detect required column(s): {missing}. "
            f"Columns found in file: {list(raw.columns)}"
        )

    report = DataQualityReport()
    report.total_rows = len(raw)

    df = pd.DataFrame()
    df["customer_id"] = raw[mapping["customer_id"]].astype(str).str.strip()
    df["date"] = pd.to_datetime(raw[mapping["date"]], errors="coerce")
    df["description"] = raw[mapping["description"]].astype(str).str.strip()
    df["amount"] = pd.to_numeric(raw[mapping["amount"]], errors="coerce")
    df["type"] = (
        raw[mapping["type"]].astype(str).str.strip().str.lower() if mapping.get("type") else None
    )
    df["category"] = (
        raw[mapping["category"]].astype(str).str.strip() if mapping.get("category") else None
    )
    df["balance"] = (
        pd.to_numeric(raw[mapping["balance"]], errors="coerce") if mapping.get("balance") else None
    )

    # data quality: missing required fields
    missing_required_mask = (
        df["customer_id"].isna() | (df["customer_id"].str.strip() == "") |
        df["description"].isna()
    )
    report.dropped_missing_required = int(missing_required_mask.sum())

    invalid_amount_mask = df["amount"].isna()
    report.dropped_invalid_amount = int((invalid_amount_mask & ~missing_required_mask).sum())

    invalid_date_mask = df["date"].isna()
    report.dropped_invalid_date = int(
        (invalid_date_mask & ~missing_required_mask & ~invalid_amount_mask).sum()
    )

    keep_mask = ~(missing_required_mask | invalid_amount_mask | invalid_date_mask)
    clean = df[keep_mask].copy()
    report.kept_rows = len(clean)

    if clean.empty:
        raise ValueError("No valid rows remained after cleaning. Please check the file's data.")

    # sign convention: if amounts are unsigned but a debit/credit type exists, apply sign
    if clean["type"].notna().any():
        is_debit = clean["type"].str.contains("debit|expense|dr|withdraw", na=False)
        is_credit = clean["type"].str.contains("credit|income|cr|deposit|salary", na=False)
        if (clean["amount"] >= 0).all() and (is_debit.any() or is_credit.any()):
            clean.loc[is_debit, "amount"] = -clean.loc[is_debit, "amount"].abs()
            clean.loc[is_credit, "amount"] = clean.loc[is_credit, "amount"].abs()

    clean["is_income"] = clean["amount"] > 0
    clean["is_expense"] = clean["amount"] < 0
    clean = clean.sort_values("date").reset_index(drop=True)

    return clean, report, mapping


def get_customer_list(df: pd.DataFrame) -> list[str]:
    return sorted(df["customer_id"].dropna().unique().tolist())


def split_by_customer(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {cid: df[df["customer_id"] == cid].copy().reset_index(drop=True) for cid in get_customer_list(df)}


def prepare_customer_df(df: pd.DataFrame, starting_balance: float = 0.0) -> pd.DataFrame:
    """Add time features + running balance + cleaned text for one customer."""
    df = df.copy().sort_values("date")
    df["year_month"] = df["date"].dt.to_period("M").astype(str)
    df["is_weekend"] = df["date"].dt.dayofweek >= 5

    if df["balance"].notna().any():
        df["computed_balance"] = df["balance"].ffill()
    else:
        df["computed_balance"] = starting_balance + df["amount"].cumsum()

    def _clean_text(text: str) -> str:
        text = str(text).lower().strip()
        text = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text)
        return " ".join(text.split())

    df["clean_description"] = df["description"].apply(_clean_text)
    return df.reset_index(drop=True)
