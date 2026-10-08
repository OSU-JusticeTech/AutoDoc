"""add versioned forms and project form assignments

Revision ID: b759e70b1e95
Revises: 4b1e7c2a9f30
Create Date: 2026-10-08 00:00:00.000000

"""
from datetime import UTC, datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b759e70b1e95"
down_revision: Union[str, Sequence[str], None] = "4b1e7c2a9f30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_INITIAL_FORMS = [
    {
        "id": "532b-v1",
        "code": "532b",
        "version": "v1",
        "name": "Articles of Incorporation (Form 532B)",
        "interview_path": "docassemble.playground1:532b-v1.yml",
        "is_default": True,
    },
    {
        "id": "mock-v1",
        "code": "mock",
        "version": "v1",
        "name": "Mock form",
        "interview_path": "docassemble.playground1:mock-v1.yml",
        "is_default": False,
    },
]


def _format_rows(rows: list[tuple], limit: int = 10) -> str:
    row_strings = []
    for row in rows[:limit]:
        row_strings.append(str(tuple(row)))
    formatted = ", ".join(row_strings)
    if len(rows) > limit:
        formatted += f", ... ({len(rows) - limit} more)"
    return formatted


def _validate_upgrade_data(bind: sa.Connection) -> None:
    """Reject data that cannot be converted to a valid assigned version."""
    problems: list[str] = []

    unknown_form_ids = bind.execute(
        sa.text(
            "SELECT id, form_id FROM documents "
            "WHERE form_id IS NOT NULL "
            "AND form_id NOT IN ('523b', 'mock', '532b-v1', 'mock-v1') "
            "ORDER BY id"
        )
    ).all()
    if unknown_form_ids:
        problems.append(
            "documents reference unknown form IDs (document_id, form_id): "
            f"{_format_rows(unknown_form_ids)}. Add an explicit version mapping before upgrading."
        )

    half_linked_documents = bind.execute(
        sa.text(
            "SELECT id, project_id, form_id FROM documents "
            "WHERE (project_id IS NULL AND form_id IS NOT NULL) "
            "OR (project_id IS NOT NULL AND form_id IS NULL) "
            "ORDER BY id"
        )
    ).all()
    if half_linked_documents:
        problems.append(
            "documents link only one of project_id and form_id "
            "(document_id, project_id, form_id): "
            f"{_format_rows(half_linked_documents)}. Set both values or clear both values before upgrading."
        )

    duplicate_drafts = bind.execute(
        sa.text(
            "SELECT project_id, "
            "CASE form_id "
            "WHEN '523b' THEN '532b-v1' "
            "WHEN 'mock' THEN 'mock-v1' "
            "ELSE form_id END AS versioned_form_id, "
            "COUNT(*) AS document_count "
            "FROM documents "
            "WHERE project_id IS NOT NULL "
            "AND form_id IN ('523b', 'mock', '532b-v1', 'mock-v1') "
            "GROUP BY project_id, "
            "CASE form_id "
            "WHEN '523b' THEN '532b-v1' "
            "WHEN 'mock' THEN 'mock-v1' "
            "ELSE form_id END "
            "HAVING COUNT(*) > 1 "
            "ORDER BY project_id, versioned_form_id"
        )
    ).all()
    if duplicate_drafts:
        problems.append(
            "documents would collide after version mapping "
            "(project_id, versioned_form_id, document_count): "
            f"{_format_rows(duplicate_drafts)}. Keep one draft per project and form version before upgrading."
        )

    if problems:
        raise RuntimeError("Cannot upgrade to versioned forms:\n- " + "\n- ".join(problems))


def _validate_downgrade_data(bind: sa.Connection) -> None:
    """Reject form versions that the prior schema cannot represent."""
    additional_versions = bind.execute(
        sa.text(
            "SELECT id, code, version FROM forms "
            "WHERE id NOT IN ('532b-v1', 'mock-v1') "
            "ORDER BY id"
        )
    ).all()
    unexpected_document_versions = bind.execute(
        sa.text(
            "SELECT id, form_id FROM documents "
            "WHERE form_id IS NOT NULL "
            "AND form_id NOT IN ('532b-v1', 'mock-v1') "
            "ORDER BY id"
        )
    ).all()

    problems: list[str] = []
    if additional_versions:
        problems.append(
            "form catalogue contains versions added after this migration "
            "(form_id, code, version): "
            f"{_format_rows(additional_versions)}. Remove or export those versions before downgrading."
        )
    if unexpected_document_versions:
        problems.append(
            "documents use form IDs that cannot be restored to the legacy identifiers "
            "(document_id, form_id): "
            f"{_format_rows(unexpected_document_versions)}. Restore them to a known v1 ID before downgrading."
        )
    if problems:
        raise RuntimeError("Cannot downgrade versioned forms losslessly:\n- " + "\n- ".join(problems))


def upgrade() -> None:
    """Create the versioned catalogue and make project drafts reference assignments."""
    bind = op.get_bind()
    _validate_upgrade_data(bind)

    forms = op.create_table(
        "forms",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("interview_path", sa.String(), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", "version", name="uq_forms_code_version"),
        sa.UniqueConstraint("interview_path", name="uq_forms_interview_path"),
    )
    op.create_index(
        "uq_forms_default_code",
        "forms",
        ["code"],
        unique=True,
        sqlite_where=sa.text("is_default = 1"),
        postgresql_where=sa.text("is_default = true"),
    )
    op.bulk_insert(forms, _INITIAL_FORMS)

    op.create_table(
        "project_assigned_forms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("form_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["form_id"], ["forms.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id", "form_id", name="uq_project_assigned_forms_project_form"
        ),
    )

    assignment_created_at = datetime.now(UTC).replace(tzinfo=None)
    bind.execute(
        sa.text(
            "INSERT INTO project_assigned_forms (project_id, form_id, created_at) "
            "SELECT id, '532b-v1', :created_at FROM projects"
        ),
        {"created_at": assignment_created_at},
    )
    bind.execute(
        sa.text(
            "INSERT INTO project_assigned_forms (project_id, form_id, created_at) "
            "SELECT DISTINCT project_id, 'mock-v1', :created_at "
            "FROM documents "
            "WHERE project_id IS NOT NULL AND form_id IN ('mock', 'mock-v1')"
        ),
        {"created_at": assignment_created_at},
    )

    bind.execute(
        sa.text(
            "UPDATE documents SET form_id = "
            "CASE form_id "
            "WHEN '523b' THEN '532b-v1' "
            "WHEN 'mock' THEN 'mock-v1' "
            "ELSE form_id END "
            "WHERE form_id IN ('523b', 'mock')"
        )
    )

    with op.batch_alter_table("documents") as batch_op:
        batch_op.create_check_constraint(
            "ck_documents_project_and_form_together",
            "(project_id IS NULL AND form_id IS NULL) OR "
            "(project_id IS NOT NULL AND form_id IS NOT NULL)",
        )
        batch_op.create_unique_constraint(
            "uq_documents_project_form", ["project_id", "form_id"]
        )
        batch_op.create_foreign_key(
            "fk_documents_project_assigned_form",
            "project_assigned_forms",
            ["project_id", "form_id"],
            ["project_id", "form_id"],
        )


def downgrade() -> None:
    """Restore legacy document identifiers after a lossless preflight."""
    bind = op.get_bind()
    _validate_downgrade_data(bind)

    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_constraint("fk_documents_project_assigned_form", type_="foreignkey")
        batch_op.drop_constraint("uq_documents_project_form", type_="unique")
        batch_op.drop_constraint("ck_documents_project_and_form_together", type_="check")

    bind.execute(
        sa.text(
            "UPDATE documents SET form_id = "
            "CASE form_id "
            "WHEN '532b-v1' THEN '523b' "
            "WHEN 'mock-v1' THEN 'mock' "
            "ELSE form_id END "
            "WHERE form_id IN ('532b-v1', 'mock-v1')"
        )
    )

    op.drop_table("project_assigned_forms")
    op.drop_table("forms")
