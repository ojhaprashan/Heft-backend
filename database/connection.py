"""
MongoDB Database Connection Module
Handles connection to MongoDB and provides database instance
"""

from motor.motor_asyncio import AsyncIOMotorClient
from os import getenv
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MongoDB Configuration
MONGODB_URL = getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = getenv("DATABASE_NAME", "inventory_system")

# Global database instance
client = None  # AsyncIOMotorClient instance
database = None  # MongoDB database instance


async def connect_to_mongo():
    """
    Connect to MongoDB using Motor (async driver)
    This function should be called on application startup
    """
    global client, database
    print(f"Connecting to MongoDB at {MONGODB_URL}...")
    client = AsyncIOMotorClient(MONGODB_URL)
    database = client[DATABASE_NAME]
    print("[SUCCESS] Connected to MongoDB successfully")


async def close_mongo_connection():
    """
    Close MongoDB connection
    This function should be called on application shutdown
    """
    global client
    if client is not None:
        client.close()
        print("[SUCCESS] MongoDB connection closed")


def get_database():
    """
    Get the database instance
    Returns the MongoDB database object for use in routes/controllers
    """
    global database
    if database is None:
        raise Exception("Database not initialized. Call connect_to_mongo() first.")
    return database
