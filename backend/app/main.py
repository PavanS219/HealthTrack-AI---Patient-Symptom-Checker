"""The web server: API routes, error messages and the web page."""
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config, storage
from app.predictor import NoSymptomsError, PredictionFailedError, SymptomPredictor
from app.schemas import PredictRequest, SaveRequest

logger = logging.getLogger("healthtrack")


def load_predictor(model_path):
    """Load the model. If that fails the app still starts, and predictions give an error."""
    try:
        return SymptomPredictor.load(model_path)
    except Exception:
        logger.exception("Could not load the model from %s", model_path)
        return None


def create_app(model_path=config.MODEL_PATH, database_path=config.DATABASE_PATH):
    app = FastAPI(title="HealthTrack AI")
    storage.create_table(database_path)
    predictor = load_predictor(model_path)

    # ----- errors: every error is sent as {"error": "message"}
    @app.exception_handler(NoSymptomsError)
    async def handle_no_symptoms(request: Request, error: NoSymptomsError):
        return JSONResponse({"error": str(error)}, status_code=400)

    @app.exception_handler(PredictionFailedError)
    async def handle_prediction_failed(request: Request, error: PredictionFailedError):
        return JSONResponse({"error": str(error)}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def handle_bad_request(request: Request, error: RequestValidationError):
        return JSONResponse({"error": "Invalid request"}, status_code=400)

    # ----- routes
    @app.get("/api/health")
    def health():
        return {"status": "ok", "model_loaded": predictor is not None}

    @app.get("/api/symptoms")
    def symptoms():
        if predictor is None:
            raise PredictionFailedError(config.MESSAGE_CANNOT_PREDICT)
        return {"symptoms": [name.replace("_", " ") for name in predictor.symptoms]}

    @app.post("/api/predict")
    def predict(body: PredictRequest):
        if predictor is None:
            return JSONResponse({"error": config.MESSAGE_CANNOT_PREDICT}, status_code=503)
        return predictor.predict(body.symptoms)

    @app.post("/api/results", status_code=201)
    def save_result(body: SaveRequest):
        predictions = [item.model_dump() for item in body.predictions]
        return storage.save_result(database_path, body.symptoms, predictions)

    @app.get("/api/results")
    def list_results():
        return {"results": storage.list_results(database_path)}

    @app.get("/api/results/{result_id}")
    def get_result(result_id: int):
        result = storage.get_result(database_path, result_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Result not found")
        return result

    # The web page comes from the same server, so one command runs everything.
    # This goes last so it never hides the /api routes above.
    if config.FRONTEND_FOLDER.is_dir():
        app.mount("/", StaticFiles(directory=config.FRONTEND_FOLDER, html=True), name="frontend")

    return app


app = create_app()
