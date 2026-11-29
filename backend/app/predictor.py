"""Loads the trained model and turns symptoms into a ranked list of conditions."""
import joblib
import numpy as np

from app import config
from app.parser import find_symptoms


class NoSymptomsError(Exception):
    """The user did not type any symptom."""


class PredictionFailedError(Exception):
    """The model could not give a prediction."""


class SymptomPredictor:
    def __init__(self, model, symptoms):
        self.model = model
        self.symptoms = symptoms   # the symptom names, in the order the model was trained on

    @classmethod
    def load(cls, model_path):
        saved = joblib.load(model_path)
        return cls(saved["model"], saved["symptoms"])

    def make_vector(self, matched_symptoms):
        """One 0/1 number per known symptom: 1 means the user has it."""
        return [1 if symptom in matched_symptoms else 0 for symptom in self.symptoms]

    def predict(self, raw_symptoms):
        matched, unrecognized = find_symptoms(raw_symptoms, self.symptoms)

        if not matched and not unrecognized:
            raise NoSymptomsError(config.MESSAGE_NO_SYMPTOMS)
        if not matched:
            raise PredictionFailedError(config.MESSAGE_CANNOT_PREDICT)

        try:
            probabilities = self.model.predict_proba([self.make_vector(matched)])[0]
        except Exception as error:   # any model problem becomes the same friendly error
            raise PredictionFailedError(config.MESSAGE_CANNOT_PREDICT) from error

        best_first = np.argsort(probabilities)[::-1][:config.NUMBER_OF_RESULTS]
        predictions = []
        for index in best_first:
            predictions.append({
                "condition": str(self.model.classes_[index]),
                "confidence": round(float(probabilities[index]), 4),
            })

        return {
            "matched_symptoms": matched,
            "unrecognized_symptoms": unrecognized,
            "predictions": predictions,
        }
