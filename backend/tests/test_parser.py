from app.parser import find_symptoms, split_text

KNOWN = ["fever", "sore_throat", "fatigue", "headache", "diarrhea", "cough"]


def test_split_text_handles_commas_and_the_word_and():
    assert split_text("Fever, sore throat and cough") == ["fever", "sore throat", "cough"]


def test_split_text_accepts_a_list_and_ignores_blanks():
    assert split_text(["fever", "  ", "cough"]) == ["fever", "cough"]


def test_split_text_handles_nothing():
    assert split_text(None) == []
    assert split_text("   ,  ; ") == []


def test_exact_names_and_everyday_words_are_matched():
    matched, unrecognized = find_symptoms("sore throat, tired", KNOWN)
    assert matched == ["sore_throat", "fatigue"]
    assert unrecognized == []


def test_a_small_typo_is_fixed():
    matched, _ = find_symptoms("hedache", KNOWN)
    assert matched == ["headache"]


def test_unknown_words_are_listed_and_repeats_are_removed():
    matched, unrecognized = find_symptoms("fever, fever, banana", KNOWN)
    assert matched == ["fever"]
    assert unrecognized == ["banana"]
