"""
classifier.py

Feature 2 — AI Transaction Classification.

TF-IDF + Logistic Regression pipeline that categorizes transaction
descriptions automatically. If the uploaded file already has a category
column, that's trusted; otherwise the model is trained on keyword-based
weak labels and used to classify every transaction. No manual
categorization is ever required from the user.
"""

from __future__ import annotations

import re

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

CATEGORIES = [
    "Groceries", "Dining", "Transportation", "Shopping", "Bills",
    "Healthcare", "Entertainment", "Salary", "Transfer", "Cash Withdrawal", "Other",
]

KEYWORD_RULES: dict[str, list[str]] = {
    "Groceries": ["grocery", "market", "hypermarket", "panda", "danube", "carrefour", "tamimi", "lulu"],
    "Dining": ["restaurant", "cafe", "coffee", "starbucks", "mcdonald", "kfc", "food", "dining", "burger"],
    "Transportation": ["uber", "careem", "taxi", "fuel", "petrol", "gas station", "parking", "aramco", "sapco"],
    "Shopping": ["mall", "amazon", "noon", "shein", "store", "shopping", "retail", "ikea", "extra"],
    "Bills": ["stc", "mobily", "zain", "electricity", "water bill", "internet", "utility", "sewa", "rent"],
    "Healthcare": ["pharmacy", "hospital", "clinic", "medical", "dr.", "nahdi", "dawaa"],
    "Entertainment": ["cinema", "netflix", "spotify", "game", "entertainment", "vox", "shahid", "anghami"],
    "Salary": ["salary", "payroll", "wages"],
    "Transfer": ["transfer", "sent to", "received from", "internal transfer", "iban"],
    "Cash Withdrawal": ["atm", "cash withdrawal", "withdraw"],
}

_trained_model_cache: dict[str, Pipeline] = {}


def _weak_label(description: str) -> str | None:
    text = description.lower()
    for category, keywords in KEYWORD_RULES.items():
        if any(re.search(re.escape(kw), text) for kw in keywords):
            return category
    return None


def _train_classifier(descriptions: list[str], labels: list[str]) -> Pipeline:
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    pipeline.fit(descriptions, labels)
    return pipeline


def categorize_transactions(df: pd.DataFrame, cache_key: str | None = None) -> pd.DataFrame:
    """
    Return a copy of df with a guaranteed, non-null `category` column.
    `cache_key` (e.g. the customer_id or upload id) lets a trained model be
    reused across calls within the same session instead of retraining.
    """
    df = df.copy()
    if "clean_description" not in df.columns:
        df["clean_description"] = df["description"].astype(str).str.lower()

    has_real_categories = df["category"].notna().any() and df["category"].nunique(dropna=True) > 1

    if has_real_categories:
        df["category"] = df["category"].fillna("Other")
        return df

    weak_labels = df["clean_description"].apply(_weak_label)
    df["category"] = weak_labels
    unlabeled_mask = df["category"].isna()
    labeled = df[~unlabeled_mask]

    if unlabeled_mask.any() and labeled["category"].nunique() >= 2:
        cache_key = cache_key or "default"
        model = _trained_model_cache.get(cache_key)
        if model is None:
            model = _train_classifier(list(labeled["clean_description"]), list(labeled["category"]))
            _trained_model_cache[cache_key] = model
        predicted = model.predict(df.loc[unlabeled_mask, "clean_description"])
        df.loc[unlabeled_mask, "category"] = predicted

    df["category"] = df["category"].fillna("Other")
    return df
