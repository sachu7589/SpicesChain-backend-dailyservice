from pymongo import MongoClient
from typing import Generator
import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB connection string
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb+srv://spiceschain:12345@cluster0.0lbyq9u.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")

client = MongoClient(MONGODB_URL)
database = client.test

def get_database():
    """Get database instance"""
    return database
