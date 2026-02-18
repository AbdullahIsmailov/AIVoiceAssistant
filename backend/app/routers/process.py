from fastapi import APIRouter, Depends
from pydantic import BaseModel
import sys
import os

# Add project root to sys.path to import ml
sys.path.append(os.path.join(os.path.dirname(__file__), "../../../"))

from ml.nlu_engine import NLUEngine
from .. import auth, models

router = APIRouter(
    prefix="/process",
    tags=["process"],
)

# Initialize NLU Engine once (or on request, but once is better)
nlu_engine = NLUEngine()


class TextRequest(BaseModel):
    text: str


@router.post("/text")
def process_text(
    request: TextRequest,
    current_user: models.User = Depends(auth.get_current_active_user),
):
    """
    Process free-form text into structured intent/slots.
    Include the original text so the client can use it for logging/audit.
    """
    intent_data = nlu_engine.parse(request.text)
    intent_data["raw_text"] = request.text
    return intent_data
