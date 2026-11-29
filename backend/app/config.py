"""Settings used across the project: file locations, numbers and the error messages."""
from pathlib import Path

BASE_FOLDER = Path(__file__).resolve().parent.parent   # the "backend" folder

DATA_PATH = BASE_FOLDER / "data" / "symptom_dataset.csv"
MODEL_PATH = BASE_FOLDER / "models" / "condition_model.joblib"
METRICS_PATH = BASE_FOLDER / "models" / "metrics.json"
DATABASE_PATH = BASE_FOLDER / "data" / "healthtrack.db"
FRONTEND_FOLDER = BASE_FOLDER.parent / "frontend"

NUMBER_OF_RESULTS = 3  
RANDOM_SEED = 42        # a fixed seed gives the same results every run

MESSAGE_NO_SYMPTOMS = "Please enter at least one symptom"
MESSAGE_CANNOT_PREDICT = "Unable to predict conditions at this time"
