import bcrypt
from pymongo import MongoClient

# Connect to MongoDB Atlas
client = MongoClient("mongodb+srv://maddyshah462_db_user:ICwAiZVYwV9Orm4K@cluster1.pcve4ja.mongodb.net/")
db = client["HostelManagementSystem_DB"]

# Generate correct bcrypt hash for Soham@123
plain_password = "Soham@123"
hashed_password = bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# Update or insert the user
db.users.update_one(
    {"username": "Soham"},
    {"$set": {"password": hashed_password, "role": "student"}},
    upsert=True
)

# Verify it instantly
user = db.users.find_one({"username": "Soham"})
is_valid = bcrypt.checkpw(plain_password.encode('utf-8'), user["password"].encode('utf-8'))

print(f"User Soham updated successfully!")
print(f"Password check test result: {is_valid}")

import bcrypt
from pymongo import MongoClient

# Connect to MongoDB Atlas
client = MongoClient("mongodb+srv://maddyshah462_db_user:ICwAiZVYwV9Orm4K@cluster1.pcve4ja.mongodb.net/")
db = client["HostelManagementSystem_DB"]

# Generate correct bcrypt hash for Krishna@123
plain_password = "Krishna@123"
hashed_password = bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# Update or insert the user
db.users.update_one(
    {"username": "Krishna1"},
    {"$set": {"password": hashed_password, "role": "student"}},
    upsert=True
)

# Verify it instantly
user = db.users.find_one({"username": "Krishna1"})
is_valid = bcrypt.checkpw(plain_password.encode('utf-8'), user["password"].encode('utf-8'))

print(f"User Krishna added/updated successfully!")
print(f"Password check test result: {is_valid}")