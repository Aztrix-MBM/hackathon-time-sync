import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.models import Availability, Task, Team, TeamAlertConfig, TeamMember, User, UserProfile  # noqa: F401
from app.routes import alerts, assistant, auth, availability, discover, tasks, teams, ws

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Hackathon Time-Sync API", version="0.1.0")

frontend_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
origins = [origin.strip() for origin in frontend_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(teams.router)
app.include_router(availability.router)
app.include_router(tasks.router)
app.include_router(discover.router)
app.include_router(assistant.router)
app.include_router(alerts.router)
app.include_router(ws.router)


@app.get("/health")
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
