"""
FastAPI Backend for Inventory Management System
Main application entry point with Zoho Integration and RBAC
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from apscheduler.schedulers.background import BackgroundScheduler
from database.connection import connect_to_mongo, close_mongo_connection
from routes.zoho_routes import router as zoho_router
from routes.inventory_routes import router as inventory_router
from routes.auth_routes import router as auth_router
from routes.jwt_auth_routes import router as jwt_auth_router
from routes.rbac_routes import router as rbac_router
from routes.user_routes import router as user_router
from routes.quotation_routes import router as quotation_router
from routes.backup_routes import router as backup_router
from utils.seed_data import seed_initial_users
from utils.backup_manager import backup_manager

# Global scheduler instance
scheduler = BackgroundScheduler()

# Create FastAPI application
app = FastAPI(
    title="Inventory Management System API",
    description="Backend API for Inventory Management System with Zoho Integration and RBAC",
    version="2.0.0"
)


# Custom Exception Handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    """
    Custom handler for Pydantic validation errors
    Formats errors in a user-friendly way for the frontend
    """
    errors = []
    
    for error in exc.errors():
        field_name = error["loc"][1] if len(error["loc"]) > 1 else "unknown"
        error_type = error["type"]
        
        # Create user-friendly error messages
        if error_type == "string_too_short":
            message = f"{field_name}: Must be at least {error['ctx'].get('min_length', 1)} characters long"
        elif error_type == "string_too_long":
            message = f"{field_name}: Must be at most {error['ctx'].get('max_length')} characters long"
        elif error_type == "value_error":
            message = f"{field_name}: {error.get('msg', 'Invalid value')}"
        elif error_type == "type_error":
            message = f"{field_name}: Invalid type - {error.get('msg', 'Expected different type')}"
        elif error_type == "missing":
            message = f"{field_name}: This field is required"
        else:
            message = f"{field_name}: {error.get('msg', 'Invalid input')}"
        
        errors.append({
            "field": field_name,
            "message": message
        })
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation Error",
            "message": "Please check the following fields:",
            "details": errors
        }
    )

# Configure CORS (Cross-Origin Resource Sharing)
# This allows requests from your React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(zoho_router)
app.include_router(inventory_router)
app.include_router(auth_router)
app.include_router(jwt_auth_router)
app.include_router(rbac_router)
app.include_router(user_router)
app.include_router(quotation_router)
app.include_router(backup_router)


# Event Handlers
@app.on_event("startup")
async def startup_event():
    """
    Called when the FastAPI application starts
    Initializes MongoDB connection, seeds default users, and starts backup scheduler
    """
    await connect_to_mongo()
    await seed_initial_users()
    
    # Initialize backup scheduler
    if not scheduler.running:
        # Schedule automated backup every day at 2:00 AM
        scheduler.add_job(
            backup_manager.create_backup,
            'cron',
            hour=2,
            minute=0,
            id='daily_backup_job',
            name='Daily Database Backup at 2:00 AM',
            replace_existing=True
        )
        
        # Schedule cleanup of old backups daily at 2:30 AM (after backup completes)
        scheduler.add_job(
            backup_manager.cleanup_old_backups,
            'cron',
            hour=2,
            minute=30,
            kwargs={'days_to_keep': 7},
            id='cleanup_backup_job',
            name='Cleanup Old Backups',
            replace_existing=True
        )
        
        scheduler.start()
        print("✅ Backup scheduler started - Daily backups scheduled at 2:00 AM")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Called when the FastAPI application shuts down
    Closes MongoDB connection and stops the scheduler
    """
    # Shutdown scheduler
    if scheduler.running:
        scheduler.shutdown()
        print("✅ Backup scheduler stopped")
    
    await close_mongo_connection()


# Routes
@app.get("/")
async def root():
    """
    Hello World endpoint
    Returns a simple greeting message
    """
    return JSONResponse(
        status_code=200,
        content={"message": "Hello World from FastAPI backend"}
    )


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    Verify the API is running and accessible
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "message": "Inventory Management System API is running"
        }
    )


# Entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
