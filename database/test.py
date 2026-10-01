from database import SessionLocal
from models import Form, Project, ProjectAssignedForm

db = SessionLocal()

f = Form(code="532B", version=1, yaml_file="532b_v1.yaml", is_default=True)
db.add(f)
db.commit()
db.refresh(f)

p = Project(name="Test Nonprofit")
db.add(p)
db.flush()
for form in db.query(Form).filter(Form.is_default == True).all():
    db.add(ProjectAssignedForm(project_id=p.id, form_id=form.id))
db.commit()

print(db.query(ProjectAssignedForm).all())
db.close()
