"""
Create the mock dataset (data/symptom_dataset.csv).

Run:  python -m ml.generate_dataset
"""
import random

import pandas as pd

from app import config
from ml.condition_profiles import PROFILES, SYMPTOMS

NOISE_RATE = 0.05
REPORT_RATE = 0.7
PATIENTS_PER_CONDITION = 500


def find_defining_symptoms(condition, noise_rate=NOISE_RATE, how_many=2):
    """The likely symptoms of this condition that are rare in the other conditions."""
    scores = []
    for symptom, chance in PROFILES[condition].items():
        if chance < 0.5:
            continue   # only symptoms that most patients with the condition have

        chances_elsewhere = []
        for other_condition, other_profile in PROFILES.items():
            if other_condition != condition:
                chances_elsewhere.append(other_profile.get(symptom, noise_rate))
        average_elsewhere = sum(chances_elsewhere) / len(chances_elsewhere)

        scores.append((chance / average_elsewhere, symptom))

    scores.sort(reverse=True)
    return [symptom for score, symptom in scores[:how_many]]


def make_patient(condition, defining_symptoms, rng, noise_rate, report_rate):
    """One fake patient as a row: every symptom is 0 or 1, plus the condition."""
    profile = PROFILES[condition]
    typed_in = []
    for symptom in SYMPTOMS:
        chance = profile.get(symptom, noise_rate)   # unrelated symptoms only appear by noise
        has_symptom = rng.random() < chance
        reports_it = rng.random() < report_rate
        if has_symptom and reports_it:
            typed_in.append(symptom)

    # Rule 4: make sure at least one defining symptom is there.
    has_defining = any(symptom in typed_in for symptom in defining_symptoms)
    if not has_defining:
        weights = [profile[symptom] for symptom in defining_symptoms]
        typed_in.append(rng.choices(defining_symptoms, weights=weights)[0])

    row = {symptom: int(symptom in typed_in) for symptom in SYMPTOMS}
    row["condition"] = condition
    return row


def create_dataset(patients_per_condition=PATIENTS_PER_CONDITION, noise_rate=NOISE_RATE,
                   report_rate=REPORT_RATE, seed=config.RANDOM_SEED):
    rng = random.Random(seed)
    rows = []
    for condition in PROFILES:
        defining_symptoms = find_defining_symptoms(condition, noise_rate)
        for _ in range(patients_per_condition):
            rows.append(make_patient(condition, defining_symptoms, rng, noise_rate, report_rate))

    data = pd.DataFrame(rows)
    return data.sample(frac=1, random_state=seed).reset_index(drop=True)   # shuffle the rows


def main():
    data = create_dataset()
    config.DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(config.DATA_PATH, index=False)
    print(f"Saved {len(data)} rows, {len(SYMPTOMS)} symptoms, "
          f"{data['condition'].nunique()} conditions -> {config.DATA_PATH}")


if __name__ == "__main__":
    main()
