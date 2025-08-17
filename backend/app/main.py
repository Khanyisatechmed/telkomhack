from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import chat, intake, profiles, analytics
from app.services import store
from app.workers.scheduler import start_scheduler, stop_scheduler
from app.routes import admin

app = FastAPI(
    title="SLA Customer Support API",
    description="Customer support SLA management system with chat, ticketing, and analytics",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(intake.router)
app.include_router(profiles.router)
app.include_router(analytics.router)
app.include_router(admin.router)

# Add health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}

# STARTUP EVENT - This is what was missing!
@app.on_event("startup")
async def startup_event():
    """Initialize the application"""
    print("Starting SLA Customer Support API...")

    # Load seed data
    store.seed()

    # Start background scheduler
    start_scheduler()

    print("Application startup complete")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("Shutting down SLA Customer Support API...")
    stop_scheduler()
