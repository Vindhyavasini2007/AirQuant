"""MongoDB connection and health-check utilities using PyMongo."""

from typing import Any
from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import MONGODB_DB_NAME, MONGODB_URI


AQI_READINGS_COLLECTION = "aqi_readings"
_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Return a lazily initialized PyMongo client with a short selection timeout."""
    global _client
    if _client is None:
        _client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
    return _client


def get_database() -> Database:
    """Return the configured AirQuant MongoDB database."""
    return get_mongo_client()[MONGODB_DB_NAME]


def get_aqi_readings_collection(collection_name: str = AQI_READINGS_COLLECTION) -> Collection:
    """Return the AQI readings collection (or a specified collection name)."""
    return get_database()[collection_name]


def ensure_aqi_indexes(collection: Collection | None = None) -> list[str]:
    """Create required timestamp and unique (city, timestamp) indexes."""
    target = collection if collection is not None else get_aqi_readings_collection()
    idx1 = target.create_index([("timestamp", ASCENDING)], name="idx_timestamp")
    idx2 = target.create_index(
        [("city", ASCENDING), ("timestamp", ASCENDING)],
        unique=True,
        name="uniq_city_timestamp",
    )
    return [idx1, idx2]


def check_mongodb_connection() -> dict[str, Any]:
    """Ping MongoDB and return connection status without creating collections or data."""
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return {
            "connected": True,
            "database": MONGODB_DB_NAME,
            "detail": "MongoDB ping succeeded.",
        }
    except PyMongoError as exc:
        return {
            "connected": False,
            "database": MONGODB_DB_NAME,
            "detail": f"MongoDB unavailable: {type(exc).__name__}",
        }
    except Exception as exc:
        return {
            "connected": False,
            "database": MONGODB_DB_NAME,
            "detail": f"Unexpected MongoDB error: {type(exc).__name__}",
        }
