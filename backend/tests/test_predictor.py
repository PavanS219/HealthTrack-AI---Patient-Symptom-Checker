import json

import pytest

from app import config
from app.predictor import NoSymptomsError, PredictionFailedError, SymptomPredictor


def test_returns_three_conditions_with_confidence_scores(predictor):
    result = predictor.predict("fever, headache")
    predictions = result["predictions"]

    assert len(predictions) == 3
    for item in predictions:
        assert 0 <= item["confidence"] <= 1

    confidences = [item["confidence"] for item in predictions]
    assert confidences == sorted(confidences, reverse=True)   # most likely first


@pytest.mark.parametrize("text, expected_condition", [
    ("sneezing, itchy eyes", "Allergic Rhinitis"),
    ("burning urination, frequent urination", "Urinary Tract Infection"),
    ("wheezing, shortness of breath", "Asthma"),
    ("fever, chills, sweating", "Malaria"),
])
def test_clear_symptom_patterns_rank_the_right_condition_first(predictor, text, expected_condition):
    assert predictor.predict(text)["predictions"][0]["condition"] == expected_condition


@pytest.mark.parametrize("empty", [None, "", "   ", [], [" "]])
def test_no_symptoms_gives_the_required_message(predictor, empty):
    with pytest.raises(NoSymptomsError, match=config.MESSAGE_NO_SYMPTOMS):
        predictor.predict(empty)


def test_only_unknown_words_cannot_be_predicted(predictor):
    with pytest.raises(PredictionFailedError, match=config.MESSAGE_CANNOT_PREDICT):
        predictor.predict("banana, spaceship")


def test_a_model_crash_becomes_the_friendly_error(predictor):
    class BrokenModel:
        def predict_proba(self, rows):
            raise RuntimeError("something went wrong")

    broken = SymptomPredictor(BrokenModel(), predictor.symptoms)
    with pytest.raises(PredictionFailedError, match=config.MESSAGE_CANNOT_PREDICT):
        broken.predict("fever")


def test_saved_model_scores_are_good_enough():
    """Catches a bad retrain. The limits are lower than the real scores on purpose."""
    scores = json.loads(config.METRICS_PATH.read_text())["test"]
    assert scores["accuracy"] > 0.85
    assert scores["top3_accuracy"] > 0.95
