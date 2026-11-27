import os
import sys
import json
import datetime
import joblib
import pandas as pd
import numpy as np

import sklearn
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml_pipeline.common import load_dataset, FEATURE_NAMES, DATASET_PATHS, BASE_DIR


def train_and_evaluate_target(target_name: str, train_path: str, test_path: str, save_dir: str):
    print(f"\n==================================================")
    print(f"TRAINING AND EVALUATING MODELS FOR: {target_name.upper()}")
    print(f"Train path: {train_path}")
    print(f"Test path:  {test_path}")
    print(f"==================================================")

    # 1. Load data, deduplicate training rows, and remove exact feature overlap with test set
    X_train_raw, y_train_raw = load_dataset(train_path)
    X_test, y_test = load_dataset(test_path)

    train_combined = X_train_raw.copy()
    train_combined["_target_"] = y_train_raw.values
    before_dedup = len(train_combined)
    train_combined = train_combined.drop_duplicates()
    duplicates_removed = before_dedup - len(train_combined)

    test_feature_keys = set(map(tuple, X_test[FEATURE_NAMES].to_numpy()))
    non_overlapping_mask = [
        tuple(row) not in test_feature_keys
        for row in train_combined[FEATURE_NAMES].to_numpy()
    ]
    overlap_removed = len(train_combined) - sum(non_overlapping_mask)
    train_clean = train_combined[non_overlapping_mask].reset_index(drop=True)

    X_train = train_clean[FEATURE_NAMES]
    y_train = train_clean["_target_"]
    print(
        f"Training cleanup: raw={before_dedup}, duplicates_removed={duplicates_removed}, "
        f"test_overlap_removed={overlap_removed}, clean_train={len(X_train)}, test={len(X_test)}"
    )

    classes = sorted(list(np.unique(np.concatenate([y_train.unique(), y_test.unique()]))))

    # Candidate algorithms
    candidates = {
        "RandomForest": Pipeline([("scaler", StandardScaler()), ("clf", RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1))]),
        "ExtraTrees": Pipeline([("scaler", StandardScaler()), ("clf", ExtraTreesClassifier(n_estimators=100, random_state=42, n_jobs=-1))]),
        "GradientBoosting": Pipeline([("scaler", StandardScaler()), ("clf", GradientBoostingClassifier(n_estimators=100, random_state=42))]),
        "DecisionTree": Pipeline([("scaler", StandardScaler()), ("clf", DecisionTreeClassifier(random_state=42))]),
        "KNN": Pipeline([("scaler", StandardScaler()), ("clf", KNeighborsClassifier(n_neighbors=5))]),
        "LogisticRegression": Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))]),
        "NaiveBayes": Pipeline([("scaler", StandardScaler()), ("clf", GaussianNB())]),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    best_model_name = None
    best_cv_macro_f1 = -1.0
    best_pipeline = None

    for name, pipeline in candidates.items():
        print(f"Cross-validating & training candidate model: {name}...")
        cv_scores = cross_val_score(clone(pipeline), X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
        cv_f1_macro = float(cv_scores.mean())

        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)

        acc = accuracy_score(y_test, y_pred)
        prec_macro = precision_score(y_test, y_pred, average='macro', zero_division=0)
        rec_macro = recall_score(y_test, y_pred, average='macro', zero_division=0)
        f1_macro = f1_score(y_test, y_pred, average='macro', zero_division=0)
        f1_weighted = f1_score(y_test, y_pred, average='weighted', zero_division=0)
        cm = confusion_matrix(y_test, y_pred, labels=classes).tolist()

        metrics = {
            "algorithm": name,
            "cv_f1_macro": cv_f1_macro,
            "accuracy": float(acc),
            "precision_macro": float(prec_macro),
            "recall_macro": float(rec_macro),
            "f1_macro": float(f1_macro),
            "f1_weighted": float(f1_weighted),
            "confusion_matrix": cm,
            "classes": classes
        }

        results[name] = metrics
        print(
            f"  {name} -> CV Macro F1: {cv_f1_macro:.4f} | Test Acc: {acc:.4f} | "
            f"Test Macro F1: {f1_macro:.4f} | Weighted F1: {f1_weighted:.4f}"
        )

        # Selection criteria: highest 5-fold CV Macro F1 (keeps test set strictly held-out)
        if cv_f1_macro > best_cv_macro_f1:
            best_cv_macro_f1 = cv_f1_macro
            best_model_name = name
            best_pipeline = pipeline

    print(f"\n>>> Selected Best Model for {target_name.upper()}: {best_model_name} (CV Macro F1 = {best_cv_macro_f1:.4f})")

    # 2. Save best model artifact
    os.makedirs(save_dir, exist_ok=True)
    model_path = os.path.join(save_dir, "model.joblib")
    metadata_path = os.path.join(save_dir, "metadata.json")

    joblib.dump(best_pipeline, model_path)

    metadata = {
        "target": target_name,
        "selected_model": best_model_name,
        "selection_criterion": "5-fold StratifiedKFold CV Macro F1",
        "feature_names": FEATURE_NAMES,
        "raw_training_samples": before_dedup,
        "training_samples": len(X_train),
        "duplicates_removed": duplicates_removed,
        "test_overlap_removed": overlap_removed,
        "test_samples": len(X_test),
        "classes": classes,
        "metrics": results[best_model_name],
        "all_candidate_metrics": results,
        "training_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sklearn_version": sklearn.__version__
    }

    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved best model artifact to: {model_path}")
    print(f"Saved metadata to: {metadata_path}")

    return metadata
