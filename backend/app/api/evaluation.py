from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.evaluation import EvaluationTokenRequest, EvaluationTokenResponse
from app.services.evaluation_service import create_evaluation_user


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"],
)


@router.post("/token", response_model = EvaluationTokenResponse, status_code = status.HTTP_201_CREATED)
def generate_evaluation_token(evaluation_data: EvaluationTokenRequest, db: Session = Depends(get_db)):
    try:
        token = create_evaluation_user(db, evaluation_data)

        return {"token": token}

    except Exception:
        raise HTTPException(
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail = "Unable to create evaluation user",
        )
