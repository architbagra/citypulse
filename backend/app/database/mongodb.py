import os
import re
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL") or os.getenv("MONGODB_URI") or "mongodb://localhost:27017"
DATABASE_NAME = os.getenv("DATABASE_NAME", "citypulse")


def mask_mongo_url(url: str) -> str:
    """Redact credentials before logging a MongoDB connection URI."""
    return re.sub(r"(mongodb(?:\+srv)?://)([^:@/\s]+):([^@/\s]+)@", r"\1***:***@", url)


def _matches_filter(doc: Dict[str, Any], filter_dict: Optional[Dict[str, Any]]) -> bool:
    if not filter_dict:
        return True
    return all(doc.get(k) == v for k, v in filter_dict.items())


def _apply_projection(doc: Dict[str, Any], projection: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    result = dict(doc)
    if not projection:
        return result
    if projection.get("_id") == 0:
        result.pop("_id", None)
    return result


class InMemoryCollection:
    def __init__(self, name: str):
        self.name = name
        self.documents: List[Dict[str, Any]] = []

    async def count_documents(self, filter_dict: Optional[Dict[str, Any]] = None) -> int:
        return sum(1 for doc in self.documents if _matches_filter(doc, filter_dict))

    async def find_one(
        self,
        filter_dict: Optional[Dict[str, Any]] = None,
        projection: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        for doc in self.documents:
            if _matches_filter(doc, filter_dict):
                return _apply_projection(doc, projection)
        return None

    async def insert_one(self, doc: Dict[str, Any]):
        self.documents.append(dict(doc))
        return type("InsertResult", (), {"inserted_id": doc.get("id", "mem_id")})()

    async def insert_many(self, docs: List[Dict[str, Any]]):
        copied = [dict(d) for d in docs]
        self.documents.extend(copied)
        return type("InsertManyResult", (), {"inserted_ids": [d.get("id") for d in copied]})()

    async def update_one(self, filter_dict: Dict[str, Any], update_dict: Dict[str, Any]):
        matched = 0
        modified = 0
        sets = update_dict.get("$set")
        if sets:
            for doc in self.documents:
                if _matches_filter(doc, filter_dict):
                    matched = 1
                    doc.update(sets)
                    modified = 1
                    break
        return type("UpdateResult", (), {"matched_count": matched, "modified_count": modified})()

    def find(
        self,
        filter_dict: Optional[Dict[str, Any]] = None,
        projection: Optional[Dict[str, Any]] = None,
    ):
        matched = [_apply_projection(doc, projection) for doc in self.documents if _matches_filter(doc, filter_dict)]
        return InMemoryCursor(matched)


class InMemoryCursor:
    def __init__(self, docs: List[Dict[str, Any]]):
        self.docs = docs

    async def to_list(self, length: int = 100) -> List[Dict[str, Any]]:
        return self.docs[:length]


class InMemoryDatabase:
    def __init__(self):
        self.collections: Dict[str, InMemoryCollection] = {}

    def __getattr__(self, item: str) -> InMemoryCollection:
        if item not in self.collections:
            self.collections[item] = InMemoryCollection(item)
        return self.collections[item]


class Database:
    client = None
    db = None
    is_mongo_connected: bool = False


db_instance = Database()


async def connect_to_mongo():
    if os.getenv("SKIP_MONGO_CONNECT") == "1":
        db_instance.is_mongo_connected = False
        db_instance.db = InMemoryDatabase()
        return

    from motor.motor_asyncio import AsyncIOMotorClient

    print(f"Connecting to MongoDB at {mask_mongo_url(MONGODB_URL)}...")
    try:
        client = AsyncIOMotorClient(MONGODB_URL, serverSelectionTimeoutMS=3000)
        await client.admin.command("ping")
        db_instance.client = client
        db_instance.db = client[DATABASE_NAME]
        db_instance.is_mongo_connected = True
        print("Connected successfully to MongoDB!")
    except Exception:
        print("MongoDB unavailable. Using In-Memory Database Fallback.")
        db_instance.is_mongo_connected = False
        db_instance.db = InMemoryDatabase()


async def close_mongo_connection():
    if db_instance.is_mongo_connected and db_instance.client is not None:
        print("Closing MongoDB connection...")
        db_instance.client.close()
        db_instance.is_mongo_connected = False
        print("Closed MongoDB connection.")


def get_database():
    if db_instance.db is None:
        db_instance.db = InMemoryDatabase()
    return db_instance.db
