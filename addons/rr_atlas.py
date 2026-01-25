import os  # Pre-installed
from pymongo import MongoClient  # pip install pymongo
from dotenv import load_dotenv  # pip install python-dotenv

load_dotenv()


def startup(DB_URL):
    global client, db  # Make accessible globally
    try:
        client = MongoClient(DB_URL)  # Set DB_URL in .env file
        db = client["bucksoul"]  # Database name
        print("✓ Connected to MongoDB.")
        return db  # Return the db to main.py
    except Exception as e:
        print(f"✗ Failed to connect to MongoDB: {e}")
        exit(1)


def get_collection(name):
    return db[name]
