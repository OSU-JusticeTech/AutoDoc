from database import engine, SessionLocal
from models import (
    Base,
    User,
    NeededDocument,
    Document,
    Project,
    ProjectInvite,
    Form,
    ProjectAssignedForm,
)

Base.metadata.create_all(engine)  # safety net if migrations haven't run yet

db = SessionLocal()

# --- Original: user -> needed document -> document ---
user = User(name="Test User", email="test@example.com")
db.add(user)
db.commit()
db.refresh(user)

needed = NeededDocument(user_id=user.id, template_name="articles_of_incorporation.yaml")
db.add(needed)
db.commit()
db.refresh(needed)

doc = Document(
    needed_document_id=needed.id,
    file_name="articles_of_incorporation.pdf",
    file_path="/generated_docs/articles_of_incorporation.pdf",
)
db.add(doc)
db.commit()
db.refresh(doc)

# --- New: forms, projects, invites, and default-form assignment ---

# A default form and an old, phased-out version of the "same" form
form_v1 = Form(code="532B", version=1, yaml_file="532b_v1.yaml", is_default=False)
form_v2 = Form(code="532B", version=2, yaml_file="532b_v2.yaml", is_default=True)
db.add_all([form_v1, form_v2])
db.commit()
db.refresh(form_v1)
db.refresh(form_v2)

# Create a project — simulates a new client project being created
project = Project(name="Test Nonprofit")
db.add(project)
db.flush()

# Project should only pick up forms currently marked as default
for form in db.query(Form).filter(Form.is_default == True).all():
    db.add(ProjectAssignedForm(project_id=project.id, form_id=form.id))
db.commit()

# Law student access (public-by-default for now, but table should still work)
invite = ProjectInvite(project_id=project.id, user_id=user.id)
db.add(invite)
db.commit()

print("Seed data inserted successfully.")

print("Users:", db.query(User).all())
print("Needed documents:", db.query(NeededDocument).all())
print("Documents:", db.query(Document).all())
print("Forms:", db.query(Form).all())
print("Projects:", db.query(Project).all())
print("Project assigned forms:", db.query(ProjectAssignedForm).all())
print("Project invites:", db.query(ProjectInvite).all())

db.close()
