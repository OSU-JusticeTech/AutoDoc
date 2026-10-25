from alembic import op
import sqlalchemy as sa

revision = "e9f0a1b2c3d4"
down_revision = "c6d7e8f9a0b1"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(sa.text("""
        INSERT INTO forms (id, code, version, name, description, interview_path, is_default)
        SELECT 'charitable-registration-account-v1', 'charitable-registration-account', 'v1',
            'Ohio Attorney General Charitable Registration (Creating a User Account)',
            'This document is to aid with preparation for creating a user account online and should be used for that purpose only. It may not be used as a substitute for the online registration requirement.',
            'docassemble.playground1:charitable-registration-account-v1.yml', TRUE
        WHERE NOT EXISTS (SELECT 1 FROM forms WHERE id = 'charitable-registration-account-v1')
    """))
    op.execute(sa.text("""
        UPDATE forms SET
            name = 'Ohio Attorney General Charitable Registration (Creating a User Account)',
            interview_path = 'docassemble.playground1:charitable-registration-account-v1.yml',
            is_default = TRUE
        WHERE id = 'charitable-registration-account-v1'
    """))
    op.execute(sa.text("""
        UPDATE forms SET interview_path = 'docassemble.playground1:charitable-registration-v1.yml'
        WHERE id = 'charitable-registration-v1'
    """))
    op.execute(sa.text("""
        INSERT INTO project_assigned_forms (project_id, form_id, created_at)
        SELECT projects.id, 'charitable-registration-account-v1', CURRENT_TIMESTAMP
        FROM projects
        WHERE NOT EXISTS (
            SELECT 1 FROM project_assigned_forms
            WHERE project_id = projects.id AND form_id = 'charitable-registration-account-v1'
        )
    """))


def downgrade():
    raise RuntimeError("This migration cannot be reversed without removing project form data.")
