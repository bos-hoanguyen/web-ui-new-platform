from pymongo import MongoClient
from config.config import settings
import sys

class MongoDBClient:
    client: MongoClient = None
    db = None

    def connect(self):
        """Connect to MongoDB and cache the selected database handle."""
        try:
            print(f"Connecting to MongoDB at {settings.MONGO_HOST}:{settings.MONGO_PORT}...")
            # serverSelectionTimeoutMS=2000 ensures we fail fast if IP is wrong
            self.client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)

            # Check connection
            self.client.admin.command('ping')
            print("MongoDB Connection Successful.")

            self.db = self.client[settings.MONGO_DB_NAME]

        except Exception as e:
            print(f"ERROR: Could not connect to MongoDB: {e}")
            pass

    def get_database(self):
        """Return the active MongoDB database handle, if connected."""
        return self.db

    def close(self):
        """Close the underlying MongoDB client if it exists."""
        if self.client:
            self.client.close()

db_client = MongoDBClient()
