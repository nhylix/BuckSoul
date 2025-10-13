import os # Pre-installed
from pymongo import MongoClient # pip install pymongo
from addons.Logger import logs # Local file
from dotenv import load_dotenv # pip install python-dotenv

load_dotenv() 

def startup(DB_URL):
    global client, db # Make accessible globally
    try:
        client = MongoClient(DB_URL) # Set DB_URL in .env file
        db = client["bucksoul"] # Database name
        print("✓ Connected to MongoDB.")
        return db # Return the db to main.py
    except Exception as e:
        print(f"✗ Failed to connect to MongoDB: {e}")
        exit(1)
  
def get_collection(name):
    if name == "config":  
        return db["config"] # Configuration collection
    else:
        return None

# Default structure for new databases
DEFAULT_DOCS = [
    {
        "_id": "kill_gifs",
        "gifs": [
            "https://c.tenor.com/5Eei_cT7zZIAAAAd/tenor.gif"
        ]
    },
    {
        "_id": "miss_gifs",
        "gifs": [
            "https://c.tenor.com/wlhqh7kdtVgAAAAC/tenor.gif"
        ]
    },
    {
        "_id": "roles", # Placeholder IDs; replace with actual role IDs
        "malevolent": 000000000000000000,
        "benevolent": 000000000000000000,
        "purple": 000000000000000000,
        "crazy": 000000000000000000,
        "tien": 000000000000000000,
        "dead": 000000000000000000,
        "admin": 000000000000000000
    },
    {
        "_id": "cooldown_times", # Times in seconds
        "shoot": 60,
        "malevolent": 90,
        "benevolent": 2700,
        "crazy": 240
    }
]

def initialize_database(uri: str, db_name: str, collection_name: str = "config", full_reset: bool = False):
    """Drops the entire DB if full_reset=True, then populates it with default docs."""
    client = MongoClient(uri)
    db = client[db_name]

    if full_reset:
        print("⚠️  WARNING #1: This will permanently delete all collections in this database.")
        confirm1 = input("Type 'YES' to confirm: ")
        if confirm1 != "YES":
            print("Aborted.")
            client.close()
            return

        print("⚠️  WARNING #2: Are you absolutely sure? Type 'RESET' to continue:")
        confirm2 = input("> ")
        if confirm2 != "RESET":
            print("Aborted.")
            client.close()
            return

        print("🧨 Dropping all collections...")
        for coll_name in db.list_collection_names():
            db.drop_collection(coll_name)
            print(f"❌ Dropped collection: {coll_name}")

    collection = db[collection_name]

    for doc in DEFAULT_DOCS:
        collection.insert_one(doc)
        print(f"✅ Inserted default document: {doc['_id']}")

    client.close()
    print("✅ Database setup complete.")


if __name__ == "__main__":
    uri = input("Enter your MongoDB URI (default from .env): ").strip() or os.getenv("DB_URL")
    db_name = input("Enter database name (default 'bucksoul'): ").strip() or "bucksoul"

    mode = input("Do you want to perform a full reset? (y/N): ").lower().strip() == "y"
    initialize_database(uri, db_name=db_name, full_reset=mode)

    

