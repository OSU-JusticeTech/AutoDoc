from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.routers.project_documents import ProfileQuestionType
from models import User, UserProfileQuestion

router = APIRouter(prefix="/api/profile-questions", tags=["profile questions"])


class ProfileQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    question: str
    question_type: ProfileQuestionType
    # Only set when question_type is "select".
    choices: list[str] | None
    section: str
    sort_order: int
    help_text: str
    show_when: dict[str, str] | None


@router.get("", response_model=list[ProfileQuestionOut])
def list_profile_questions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserProfileQuestion]:
    # Disabled questions are left out; their saved answers are still served by
    # the project documents' profile-answers route.
    query = db.query(UserProfileQuestion).filter(UserProfileQuestion.is_enabled.is_(True))
    return query.order_by(
        UserProfileQuestion.sort_order,
        UserProfileQuestion.section,
        UserProfileQuestion.id,
    ).all()
