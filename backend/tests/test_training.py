import json

import pandas as pd
import pytest

from ml import train
from ml.generate_dataset import create_dataset


def test_train_and_save_creates_model_and_metrics(tmp_path):
    data = create_dataset(patients_per_condition=40)
    symptoms, conditions = data.drop(columns="condition"), data["condition"]

    metrics = train.train_and_save(symptoms, conditions, tmp_path / "m.joblib", tmp_path / "m.json")

    assert (tmp_path / "m.joblib").exists()
    assert json.loads((tmp_path / "m.json").read_text())["selected_model"] == metrics["selected_model"]
    assert metrics["selected_model"] in train.make_models()
    assert 0 <= metrics["test"]["accuracy"] <= 1


def test_load_own_data_cleans_the_file(tmp_path):
    csv_file = tmp_path / "own.csv"
    pd.DataFrame({
        "fever ": [1, 1, 0, 0],
        "Unnamed: 2": [None] * 4,
        "disease": ["Flu", "Flu", "Cold", "Cold"],
    }).to_csv(csv_file, index=False)

    symptoms, conditions = train.load_own_data(csv_file, "disease", top=0)

    assert list(symptoms.columns) == ["fever"]        # spaces and the Unnamed column are gone
    assert len(symptoms) == 2                         # repeated rows were removed


def test_top_keeps_only_the_most_common_conditions(tmp_path):
    csv_file = tmp_path / "own.csv"
    pd.DataFrame({
        "fever": [1, 0, 1, 0, 1, 1],
        "cough": [0, 1, 1, 0, 0, 1],
        "disease": ["A", "A", "A", "B", "B", "C"],
    }).to_csv(csv_file, index=False)

    _, conditions = train.load_own_data(csv_file, "disease", top=1)
    assert set(conditions) == {"A"}


def test_too_few_rows_gives_a_clear_error():
    conditions = pd.Series(["A"] * 10 + ["B"] * 10 + ["C"] * 2)
    with pytest.raises(ValueError, match="fewer than 5 rows"):
        train.check_data(conditions)
