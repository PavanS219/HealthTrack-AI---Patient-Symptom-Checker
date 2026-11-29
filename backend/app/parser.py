"""Turns text like "Fever, sore throat and tired" into symptom names the model knows."""
import re
from difflib import get_close_matches

# Everyday words people use -> the symptom name the model knows.
ALIASES = {
    "temperature": "fever", "feverish": "fever",
    "very high fever": "high_fever", "high temperature": "high_fever",
    "tired": "fatigue", "tiredness": "fatigue", "weakness": "fatigue",
    "weak": "fatigue", "exhaustion": "fatigue",
    "loose motions": "diarrhea", "loose motion": "diarrhea",
    "diarrhoea": "diarrhea", "stomach ache": "abdominal_pain",
    "stomach pain": "abdominal_pain", "belly pain": "abdominal_pain",
    "throwing up": "vomiting", "puking": "vomiting",
    "breathlessness": "shortness_of_breath", "difficulty breathing": "shortness_of_breath",
    "short of breath": "shortness_of_breath",
    "body pain": "body_ache", "body aches": "body_ache", "bodyache": "body_ache",
    "muscle ache": "muscle_pain", "muscle aches": "muscle_pain",
    "stuffy nose": "congestion", "blocked nose": "congestion", "nasal congestion": "congestion",
    "running nose": "runny_nose", "cold": "runny_nose",
    "dry cough": "dry_cough", "phlegm": "mucus_cough", "wet cough": "mucus_cough",
    "cough with phlegm": "mucus_cough",
    "pain while urinating": "burning_urination", "burning urine": "burning_urination",
    "painful urination": "burning_urination",
    "light sensitivity": "sensitivity_to_light",
    "eye pain": "pain_behind_eyes", "pain behind the eyes": "pain_behind_eyes",
    "joint ache": "joint_pain", "joint aches": "joint_pain",
    "skin rash": "rash", "rashes": "rash",
    "sweats": "sweating", "night sweats": "sweating",
    "giddiness": "dizziness", "lightheaded": "dizziness",
    "no appetite": "loss_of_appetite", "not hungry": "loss_of_appetite",
    "chest tightness": "chest_pain",
    "lower belly pain": "lower_abdominal_pain",
}

TYPO_CUTOFF = 0.8   # 1.0 means identical. 0.8 still allows a small typo.


def split_text(raw):
    """'Fever, sore throat and cough' -> ['fever', 'sore throat', 'cough']"""
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = [raw]

    pieces = []
    for text in raw:
        if not isinstance(text, str):
            continue
        for part in re.split(r",|;|\n|\band\b|\bwith\b|&", text, flags=re.IGNORECASE):
            part = re.sub(r"[^a-z0-9 ]", " ", part.lower())   # keep only letters and numbers
            part = " ".join(part.split())                    # remove extra spaces
            if part:
                pieces.append(part)
    return pieces


def match_one(text, readable_names):
    """Find the symptom for one piece of text. Returns None if nothing fits."""
    if text in readable_names:                      # 1. exact match
        return readable_names[text]
    if text in ALIASES:                             # 2. everyday word
        return ALIASES[text]
    close = get_close_matches(text, readable_names.keys(), n=1, cutoff=TYPO_CUTOFF)
    if close:                                       # 3. small typo
        return readable_names[close[0]]
    return None


def find_symptoms(raw, known_symptoms):
    """
    Returns two lists: the symptoms we recognised and the words we did not.
    The recognised list has no repeats and keeps the order the user typed.
    """
    # "sore throat" -> "sore_throat"
    readable_names = {}
    for symptom in known_symptoms:
        readable_names[symptom.replace("_", " ")] = symptom

    matched = []
    unrecognized = []
    for text in split_text(raw):
        symptom = match_one(text, readable_names)
        if symptom is None or symptom not in known_symptoms:
            unrecognized.append(text)
        elif symptom not in matched:
            matched.append(symptom)
    return matched, unrecognized
