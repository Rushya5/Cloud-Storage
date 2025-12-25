# Database Integration (PostgreSQL + SQLAlchemy + Alembic)

## Configure
Set `DATABASE_URL` in `.env`, e.g.:
```
DATABASE_URL=postgresql://user:pass@localhost:5432/cloudstorage
```

## Run migrations
```
alembic init migrations
# Configure migrations/env.py to use app.db.database:Base.metadata
# Then:
alembic revision --autogenerate -m "init"
alembic upgrade head
```

## Models
Defined in `app/db/models.py`. Session helper in `app/db/database.py`.


