from ml.condition_profiles import PROFILES, SYMPTOMS
from ml.generate_dataset import create_dataset, find_defining_symptoms


def test_dataset_has_the_expected_shape():
    data = create_dataset(patients_per_condition=20)
    assert len(data) == 20 * len(PROFILES)
    assert list(data.columns) == SYMPTOMS + ["condition"]


def test_every_patient_has_a_defining_symptom_of_their_condition():
    data = create_dataset(patients_per_condition=30)
    for condition in PROFILES:
        defining = find_defining_symptoms(condition)
        patients = data[data["condition"] == condition]
        assert (patients[defining].sum(axis=1) >= 1).all()


def test_same_seed_gives_the_same_data():
    first = create_dataset(patients_per_condition=10, seed=1)
    second = create_dataset(patients_per_condition=10, seed=1)
    assert first.equals(second)
