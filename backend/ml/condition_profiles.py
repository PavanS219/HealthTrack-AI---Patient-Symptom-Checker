"""
Mock medical knowledge. It is only used to MAKE the fake training data.

For each condition: how likely is each symptom to show up in a patient with it?
(0.90 means 90 out of 100 patients.) These numbers are invented, not real statistics.
"""

PROFILES = {
    "Common Cold": {
        "runny_nose": 0.90, "sneezing": 0.80, "sore_throat": 0.70, "cough": 0.65,
        "congestion": 0.75, "headache": 0.30, "fatigue": 0.35, "fever": 0.15,
    },
    "Influenza": {
        "fever": 0.90, "chills": 0.70, "body_ache": 0.85, "fatigue": 0.80,
        "headache": 0.65, "dry_cough": 0.70, "sore_throat": 0.45,
        "loss_of_appetite": 0.50, "muscle_pain": 0.60,
    },
    "COVID-19": {
        "fever": 0.75, "dry_cough": 0.75, "fatigue": 0.70, "loss_of_smell": 0.55,
        "loss_of_taste": 0.55, "body_ache": 0.50, "shortness_of_breath": 0.35,
        "headache": 0.45, "sore_throat": 0.40, "diarrhea": 0.15,
    },
    "Allergic Rhinitis": {
        "sneezing": 0.90, "runny_nose": 0.85, "itchy_eyes": 0.80,
        "congestion": 0.65, "headache": 0.20, "cough": 0.25,
    },
    "Migraine": {
        "headache": 0.98, "sensitivity_to_light": 0.80, "nausea": 0.70,
        "vomiting": 0.35, "dizziness": 0.40, "fatigue": 0.30,
    },
    "Gastroenteritis": {
        "diarrhea": 0.90, "vomiting": 0.75, "nausea": 0.80, "abdominal_pain": 0.75,
        "fever": 0.40, "loss_of_appetite": 0.55, "fatigue": 0.40,
    },
    "Pneumonia": {
        "fever": 0.85, "mucus_cough": 0.85, "shortness_of_breath": 0.70,
        "chest_pain": 0.60, "chills": 0.55, "fatigue": 0.65, "sweating": 0.40,
    },
    "Urinary Tract Infection": {
        "burning_urination": 0.92, "frequent_urination": 0.85,
        "lower_abdominal_pain": 0.65, "fever": 0.25, "nausea": 0.20, "fatigue": 0.25,
    },
    "Dengue": {
        "fever": 0.85, "high_fever": 0.92, "pain_behind_eyes": 0.70, "joint_pain": 0.75,
        "rash": 0.50, "headache": 0.70, "muscle_pain": 0.65, "nausea": 0.45,
        "fatigue": 0.60, "vomiting": 0.35,
    },
    "Malaria": {
        "fever": 0.85, "high_fever": 0.80, "chills": 0.90, "sweating": 0.80, "headache": 0.65,
        "nausea": 0.45, "vomiting": 0.40, "muscle_pain": 0.50, "fatigue": 0.60,
    },
    "Typhoid": {
        "fever": 0.85, "high_fever": 0.88, "abdominal_pain": 0.65, "constipation": 0.40,
        "diarrhea": 0.30, "headache": 0.60, "loss_of_appetite": 0.70,
        "fatigue": 0.65, "rash": 0.20,
    },
    "Asthma": {
        "wheezing": 0.90, "shortness_of_breath": 0.90, "dry_cough": 0.65,
        "chest_pain": 0.35, "fatigue": 0.25,
    },
}

# Every symptom that appears in any condition, in alphabetical order.
all_symptoms = set()
for profile in PROFILES.values():
    all_symptoms.update(profile)
SYMPTOMS = sorted(all_symptoms)
