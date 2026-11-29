"""Shared test setup."""
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import create_app
from app.predictor import SymptomPredictor
from ml import train


@pytest.fixture(scope="session", autouse=True)
def make_sure_model_exists():
    if not config.MODEL_PATH.exists():
        train.train_mock_model()


@pytest.fixture(scope="session")
def predictor():
    return SymptomPredictor.load(config.MODEL_PATH)


@pytest.fixture()
def client(tmp_path):
    """The app with a fresh, empty database for every test."""
    app = create_app(database_path=tmp_path / "test.db")
    return TestClient(app)


@pytest.fixture()
def client_without_model(tmp_path):
    """The app when the model file is missing: predictions must fail politely."""
    app = create_app(model_path=tmp_path / "missing.joblib", database_path=tmp_path / "test.db")
    return TestClient(app)
