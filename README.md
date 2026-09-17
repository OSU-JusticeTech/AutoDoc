# AutoDoc

Setup and high level docs

## Frontend

React app in `frontend/` (Vite).
```bash
cd frontend
npm install
npm run dev
```
## Backend
**TODO**

## Database

SQLite database using SQLAlchemy models and Alembic migrations.

### Setup
```bash
cd database
pip install -r requirements.txt
alembic upgrade head
python seed.py  # optional: inserts test data
```
### Schema

