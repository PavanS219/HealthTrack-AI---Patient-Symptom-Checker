"""The shape of the data the API accepts. Pydantic rejects anything that does not fit."""
from typing import List, Union

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    # Either "fever, cough" or ["fever", "cough"]. An empty value is checked in the
    # predictor, so the user always gets our exact message.
    symptoms: Union[str, List[str], None] = Field(default=None, max_length=1000)


class PredictionItem(BaseModel):
    condition: str = Field(min_length=1, max_length=100)
    confidence: float = Field(ge=0, le=1)


class SaveRequest(BaseModel):
    symptoms: List[str] = Field(min_length=1, max_length=50)
    predictions: List[PredictionItem] = Field(min_length=1, max_length=20)
