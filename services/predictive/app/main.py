"""Local synthetic REST harness. Do not deploy until OIDC/IAM gate is implemented."""
from datetime import datetime, timezone
from typing import Literal
import os
import secrets
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from contextlib import asynccontextmanager

from .model_loader import load_models, ModelIntegrityError
from .inference import feature_matrix
from .prediction_guard import guarded_prediction


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    route_id: str = Field(min_length=1, max_length=128)
    order_id: str = Field(min_length=1, max_length=128)
    as_of: datetime
    data_origin: Literal["synthetic"]
    feature_version: Literal["2.4.5.5-M3"]
    service_phase: Literal["BEFORE_SERVICE", "IN_SERVICE", "UNKNOWN"]
    contingency_state: Literal["NONE", "GPS_DEGRADED", "BREAKDOWN", "UNKNOWN"]
    features: dict[str, float | None]

    @field_validator("features", mode="before")
    @classmethod
    def validate_features(cls, value):
        if not isinstance(value, dict):
            raise ValueError("Expected feature object")
        feature_matrix(value)
        return value

    @field_validator("as_of")
    @classmethod
    def validate_time(cls, value):
        if value.utcoffset() is None or value > datetime.now(timezone.utc):
            raise ValueError("Expected causal timezone-aware timestamp")
        return value


def create_app(*, model_dir=None, local_token=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.models = None
        if model_dir is not None and local_token and len(local_token) >= 32:
            try:
                app.state.models = load_models(Path(model_dir))
            except ModelIntegrityError:
                pass
        yield
        app.state.models = None

    app = FastAPI(title="SmartRoute V2.5 local synthetic harness", lifespan=lifespan)

    @app.get("/health")
    def health():
        return {"status": "OK"}

    @app.get("/ready")
    def ready(request: Request):
        if getattr(request.app.state, "models", None) is None:
            raise HTTPException(503, "Models unavailable")
        return {"status": "READY"}

    @app.post("/v1/predictions")
    def predict(payload: PredictionRequest, request: Request,
                authorization: str | None = Header(default=None)):
        # Local-only token is NOT the proposed production OIDC contract.
        if not local_token or len(local_token) < 32 or not authorization:
            raise HTTPException(401, "Authentication required")
        if not secrets.compare_digest(authorization.encode("utf-8"), ("Bearer " + local_token).encode("utf-8")):
            raise HTTPException(403, "Unauthorized caller")
        models = getattr(request.app.state, "models", None)
        if models is None:
            raise HTTPException(503, "Models unavailable")
        try:
            return guarded_prediction(models, payload.model_dump(mode="json"))
        except ValueError:
            raise HTTPException(422, "Invalid predictive context") from None
        except Exception:
            raise HTTPException(503, "Inference unavailable") from None

    return app


app = create_app(model_dir=os.getenv("SMARTROUTE_LOCAL_MODEL_DIR"),
                 local_token=os.getenv("SMARTROUTE_LOCAL_TEST_TOKEN"))
