from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from models import ProfileQuestionType, User, UserProfileQuestion

router = APIRouter(prefix="/api/profile-questions", tags=["profile questions"])


class ProfileQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    question: str
    question_type: ProfileQuestionType
    # Only set when question_type is "select".
    choices: list[str] | None
    section: str
    subsection: str
    sort_order: int
    help_text: str
    show_when: dict[str, str] | None


@router.get("", response_model=list[ProfileQuestionOut])
def list_profile_questions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserProfileQuestion]:
    """Enabled questions in display order. Disabled ones are left out; their
    saved answers still appear in the project's profile answers."""
    query = db.query(UserProfileQuestion).filter(UserProfileQuestion.is_enabled.is_(True))
    return query.order_by(
        UserProfileQuestion.sort_order,
        UserProfileQuestion.section,
        UserProfileQuestion.id,
    ).all()
