"""
Train the condition model: compare three models, keep the best one and save it.
"""
import argparse
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, log_loss, top_k_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import BernoulliNB

from app import config
from ml import generate_dataset


def make_models():
    """The three models we compare (new, untrained copies each time)."""
    return {
        "BernoulliNB": BernoulliNB(),
        "LogisticRegression": LogisticRegression(max_iter=1000),
        "RandomForest": RandomForestClassifier(n_estimators=200, min_samples_leaf=3,
                                               random_state=config.RANDOM_SEED, n_jobs=-1),
    }


#loading mock data
def load_mock_data():
    """The mock dataset. It is created first if the CSV does not exist yet."""
    if not config.DATA_PATH.exists():
        generate_dataset.main()
    data = pd.read_csv(config.DATA_PATH)
    return data.drop(columns="condition"), data["condition"]


def load_own_data(csv_path, target, top):
    """
    Read your own CSV and return (symptoms, conditions).
    Repeated rows are removed first, so a copy of a row can never be in both the
    training part and the test part (that would make the score look too good).
    """
    data = pd.read_csv(csv_path)
    data = data.loc[:, ~data.columns.str.startswith("Unnamed")]   # drop empty "Unnamed" columns
    data.columns = data.columns.str.strip()
    target = target.strip()
    if target not in data.columns:
        raise ValueError(f"There is no column called '{target}'. "
                         f"The columns start with: {list(data.columns[:5])}")

    print(f"rows in file: {len(data)}")
    data = data.drop_duplicates()
    print(f"rows after removing repeats: {len(data)}")

    if top:   # keep only the most common conditions
        common = data[target].value_counts().head(top).index
        data = data[data[target].isin(common)]
        print(f"kept the {top} most common conditions: {len(data)} rows")

    return data.drop(columns=target), data[target]


#training part
def check_data(conditions):
    if conditions.nunique() < 3:
        raise ValueError("Need at least 3 different conditions.")
    if conditions.value_counts().min() < 5:
        raise ValueError("Some condition has fewer than 5 rows. Use --top to keep only common ones.")


def compare_models(X_train, y_train):
    """Score every model with 5-fold cross-validation (using the training part only)."""
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=config.RANDOM_SEED)
    scoring = {"accuracy": "accuracy", "f1": "f1_macro", "log_loss": "neg_log_loss"}

    scores = {}
    for name, model in make_models().items():
        result = cross_validate(model, X_train, y_train, cv=folds, scoring=scoring)
        scores[name] = {
            "accuracy": float(result["test_accuracy"].mean()),
            "f1_macro": float(result["test_f1"].mean()),
            "log_loss": float(-result["test_log_loss"].mean()),
        }
        print(f"{name:20s} accuracy={scores[name]['accuracy']:.3f} "
              f"f1={scores[name]['f1_macro']:.3f} log_loss={scores[name]['log_loss']:.3f}")
    return scores


def evaluate_model(model, X_test, y_test):
    """Score the final model on the test part it has never seen."""
    probabilities = model.predict_proba(X_test)
    predicted = model.classes_[np.argmax(probabilities, axis=1)]
    return {
        "accuracy": float(accuracy_score(y_test, predicted)),
        "f1_macro": float(f1_score(y_test, predicted, average="macro")),
        "top3_accuracy": float(top_k_accuracy_score(y_test, probabilities, k=3, labels=model.classes_)),
        "log_loss": float(log_loss(y_test, probabilities, labels=model.classes_)),
    }


def train_and_save(symptoms, conditions, model_path, metrics_path):
    check_data(conditions)

    # 80% to train and compare models, 20% kept back for one final check.
    X_train, X_test, y_train, y_test = train_test_split(
        symptoms.values, conditions.values, test_size=0.2,
        stratify=conditions.values, random_state=config.RANDOM_SEED)

    print(f"{len(symptoms)} rows, {symptoms.shape[1]} symptoms, {conditions.nunique()} conditions")
    print("\nCross-validation (training part):")
    scores = compare_models(X_train, y_train)

    # Lowest log-loss wins: the app shows confidence scores, and log-loss
    # punishes a model that is very sure and wrong.
    best_name = min(scores, key=lambda name: scores[name]["log_loss"])
    print(f"\nSelected: {best_name}")

    best_model = make_models()[best_name]
    best_model.fit(X_train, y_train)
    test_scores = evaluate_model(best_model, X_test, y_test)
    print("Test part:", {name: round(value, 3) for name, value in test_scores.items()})

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best_model, "symptoms": list(symptoms.columns)}, model_path)

    metrics = {
        "selected_model": best_name,
        "rows": int(len(symptoms)),
        "symptoms": int(symptoms.shape[1]),
        "conditions": int(conditions.nunique()),
        "test_rows": int(len(y_test)),
        "cross_validation": scores,
        "test": test_scores,
    }
    metrics_path.write_text(json.dumps(metrics, indent=2))
    print(f"Saved {model_path} and {metrics_path}")
    return metrics


def train_mock_model():
    """Train on the mock dataset and save to the files the app loads."""
    symptoms, conditions = load_mock_data()
    return train_and_save(symptoms, conditions, config.MODEL_PATH, config.METRICS_PATH)


def read_arguments():
    parser = argparse.ArgumentParser(description="Train the condition model.")
    parser.add_argument("--data", help="your own CSV file (default: the mock dataset)")
    parser.add_argument("--target", default="condition", help="name of the condition column")
    parser.add_argument("--top", type=int, default=0, help="keep only the N most common conditions")
    parser.add_argument("--name", default="own", help="name for the saved files")
    return parser.parse_args()


def main():
    arguments = read_arguments()
    if arguments.data is None:
        train_mock_model()
        return

    symptoms, conditions = load_own_data(arguments.data, arguments.target, arguments.top)
    folder = config.MODEL_PATH.parent
    train_and_save(symptoms, conditions,
                   folder / f"{arguments.name}_model.joblib",
                   folder / f"{arguments.name}_metrics.json")


if __name__ == "__main__":
    main()
