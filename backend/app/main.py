from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from . import models, database
from .routers import auth, users, commands, process, audit


# Temp fix for missing column
from sqlalchemy import text
try:
    with database.engine.connect() as conn:
        conn.execute(text("ALTER TABLE audit_logs ADD COLUMN command VARCHAR"))
        conn.commit()
except Exception as e:
    print(f"Migration error (expected if column exists): {e}")

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Personal Voice Assistant Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(commands.router)
app.include_router(process.router)
app.include_router(audit.router)




