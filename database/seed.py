from database import engine, SessionLocal
from models import Base, User, NeededDocument, Document

Base.metadata.create_all(engine)  # safety net if migrations haven't run yet

db = SessionLocal()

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

print("Seed data inserted successfully.")
db.close()
