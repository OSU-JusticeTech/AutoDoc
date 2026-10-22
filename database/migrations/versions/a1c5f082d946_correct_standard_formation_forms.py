from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1c5f082d946"
down_revision: Union[str, Sequence[str], None] = "f7b9d0e1c3a4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_CANONICAL_FORM_IDS = (
    "532b-v1",
    "bylaws-v1",
    "ss-4-v1",
    "1023-v1",
    "charitable-registration-v1",
)

_OBSOLETE_FORM_TARGETS = {
    "1023-ez-v1": "1023-v1",
    "1023-ez-eligibility-v1": "1023-v1",
    "charitable-registration-account-v1": "charitable-registration-v1",
}

def _formation_forms() -> dict[str, dict[str, str]]:
    path = Path(__file__).resolve().parents[2] / "formation_documents_v1.json"
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    form_values: dict[str, dict[str, str]] = {}
    for form in snapshot["forms"]:
        form_values[form["id"]] = {
            "name": form["name"],
            "description": form["description"],
        }

    missing_forms = sorted(set(_CANONICAL_FORM_IDS) - set(form_values))
    if missing_forms:
        raise RuntimeError(
            "Cannot correct standard formation forms because the formation document "
            "snapshot is missing: "
            + ", ".join(missing_forms)
        )
    return form_values

def _format_rows(rows: list[tuple], limit: int = 10) -> str:
    formatted = ", ".join(str(tuple(row)) for row in rows[:limit])
    if len(rows) > limit:
        formatted += f", ... ({len(rows) - limit} more)"
    return formatted


def _validate_data(
    bind: sa.Connection,
    forms: sa.Table,
    documents: sa.Table,
    mappings: sa.Table,
    formation_forms: dict[str, dict[str, str]],
) -> tuple[list[dict], list[dict]]:
    missing_snapshot_values = [
        form_id
        for form_id in _CANONICAL_FORM_IDS
        if not formation_forms[form_id]["name"] or not formation_forms[form_id]["description"]
    ]
    if missing_snapshot_values:
        raise RuntimeError(
            "Cannot correct standard formation forms because the formation document "
            "snapshot has empty names or descriptions for: "
            + ", ".join(missing_snapshot_values)
        )
    form_ids = set(bind.execute(sa.select(forms.c.id)).scalars())
    missing_canonical_forms = sorted(set(_CANONICAL_FORM_IDS) - form_ids)
    if missing_canonical_forms:
        raise RuntimeError(
            "Cannot correct standard formation forms because required canonical forms are "
            "missing: "
            + ", ".join(missing_canonical_forms)
            + ". Restore those form catalogue rows before upgrading."
        )

    relevant_form_ids = tuple(_CANONICAL_FORM_IDS) + tuple(_OBSOLETE_FORM_TARGETS)
    document_rows = [
        dict(row)
        for row in bind.execute(
            sa.select(
                documents.c.id,
                documents.c.project_id,
                documents.c.form_id,
                documents.c.answers,
            )
            .where(documents.c.form_id.in_(relevant_form_ids))
            .order_by(documents.c.project_id, documents.c.form_id, documents.c.id)
        ).mappings()
    ]
    mapping_rows = [
        dict(row)
        for row in bind.execute(
            sa.select(
                mappings.c.id,
                mappings.c.question_id,
                mappings.c.form_id,
                mappings.c.field_name,
            )
            .where(mappings.c.form_id.in_(relevant_form_ids))
            .order_by(mappings.c.form_id, mappings.c.field_name, mappings.c.id)
        ).mappings()
    ]

    problems: list[str] = []
    incomplete_documents = [
        (row["id"], row["project_id"], row["form_id"])
        for row in document_rows
        if (row["project_id"] is None) != (row["form_id"] is None)
    ]
    if incomplete_documents:
        problems.append(
            "documents link only one of project_id and form_id "
            "(document_id, project_id, form_id): "
            + _format_rows(incomplete_documents)
            + ". Set both values or clear both values before upgrading."
        )

    documents_by_target: dict[tuple[object, str], list[dict]] = {}
    for row in document_rows:
        target_form_id = _OBSOLETE_FORM_TARGETS.get(row["form_id"], row["form_id"])
        documents_by_target.setdefault((row["project_id"], target_form_id), []).append(row)
    conflicting_documents = []
    for (project_id, target_form_id), rows in documents_by_target.items():
        if len(rows) > 1:
            conflicting_documents.append(
                (project_id, target_form_id, tuple(row["id"] for row in rows))
            )
    if conflicting_documents:
        problems.append(
            "documents would merge into the same project form "
            "(project_id, canonical_form_id, document_ids): "
            + _format_rows(conflicting_documents)
            + ". Export and explicitly consolidate these documents before upgrading."
        )

    mappings_by_target: dict[tuple[str, str], list[dict]] = {}
    for row in mapping_rows:
        target_form_id = _OBSOLETE_FORM_TARGETS.get(row["form_id"], row["form_id"])
        mappings_by_target.setdefault((target_form_id, row["field_name"]), []).append(row)
    conflicting_mappings = []
    for (target_form_id, field_name), rows in mappings_by_target.items():
        if len({row["question_id"] for row in rows}) > 1:
            conflicting_mappings.append(
                (target_form_id, field_name, tuple(row["id"] for row in rows))
            )
    if conflicting_mappings:
        problems.append(
            "profile field mappings would assign different questions to the same variable "
            "(canonical_form_id, field_name, mapping_ids): "
            + _format_rows(conflicting_mappings)
            + ". Keep one question mapping for each form variable before upgrading."
        )

    if problems:
        raise RuntimeError(
            "Cannot correct standard formation forms:\n- " + "\n- ".join(problems)
        )
    return document_rows, mapping_rows


def upgrade() -> None:
    bind = op.get_bind()
    metadata = sa.MetaData()
    forms = sa.Table("forms", metadata, autoload_with=bind)
    projects = sa.Table("projects", metadata, autoload_with=bind)
    assignments = sa.Table("project_assigned_forms", metadata, autoload_with=bind)
    documents = sa.Table("documents", metadata, autoload_with=bind)
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)

    formation_forms = _formation_forms()
    document_rows, mapping_rows = _validate_data(
        bind, forms, documents, mappings, formation_forms
    )
    obsolete_form_ids = tuple(_OBSOLETE_FORM_TARGETS)
    existing_assignments = set(
        bind.execute(sa.select(assignments.c.project_id, assignments.c.form_id)).all()
    )
    created_at = datetime.now(UTC).replace(tzinfo=None)
    assignment_values = []
    for project_id in bind.execute(sa.select(projects.c.id)).scalars():
        for form_id in _CANONICAL_FORM_IDS:
            if (project_id, form_id) not in existing_assignments:
                assignment_values.append(
                    {"project_id": project_id, "form_id": form_id, "created_at": created_at}
                )
    if assignment_values:
        bind.execute(assignments.insert(), assignment_values)

    for old_form_id, target_form_id in _OBSOLETE_FORM_TARGETS.items():
        bind.execute(
            documents.update()
            .where(documents.c.form_id == old_form_id)
            .values(form_id=target_form_id)
        )

    mappings_by_target: dict[tuple[str, str], list[dict]] = {}
    for row in mapping_rows:
        target_form_id = _OBSOLETE_FORM_TARGETS.get(row["form_id"], row["form_id"])
        mappings_by_target.setdefault((target_form_id, row["field_name"]), []).append(row)
    for (target_form_id, _), rows in mappings_by_target.items():
        obsolete_rows = [row for row in rows if row["form_id"] in _OBSOLETE_FORM_TARGETS]
        if not obsolete_rows:
            continue
        canonical_rows = [row for row in rows if row["form_id"] == target_form_id]
        survivor = min(canonical_rows or obsolete_rows, key=lambda row: row["id"])
        duplicate_ids = [row["id"] for row in rows if row["id"] != survivor["id"]]
        if duplicate_ids:
            bind.execute(mappings.delete().where(mappings.c.id.in_(duplicate_ids)))
        if survivor["form_id"] in _OBSOLETE_FORM_TARGETS:
            bind.execute(
                mappings.update()
                .where(mappings.c.id == survivor["id"])
                .values(form_id=target_form_id)
            )

    bind.execute(assignments.delete().where(assignments.c.form_id.in_(obsolete_form_ids)))
    bind.execute(forms.delete().where(forms.c.id.in_(obsolete_form_ids)))
    for form_id in _CANONICAL_FORM_IDS:
        bind.execute(
            forms.update()
            .where(forms.c.id == form_id)
            .values(
                name=formation_forms[form_id]["name"],
                description=formation_forms[form_id]["description"],
                is_default=True,
            )
        )
    bind.execute(forms.update().where(forms.c.id == "mock-v1").values(is_default=False))


def downgrade() -> None:
    raise RuntimeError(
        "Cannot downgrade the standard formation form correction because merged form "
        "categories and deduplicated records cannot be reconstructed losslessly."
    )
