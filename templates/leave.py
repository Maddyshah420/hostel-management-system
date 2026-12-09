from pymongo import MongoClient

client = MongoClient("mongodb+srv://maddyshah462_db_user:ICwAiZVYwV9Orm4K@cluster1.pcve4ja.mongodb.net/")
db = client["HostelManagementSystem_DB"]
leaves_collection = db["leaves"]

# Clear old records and insert sample leave request
leaves_collection.delete_many({})

sample_leave = {
    "student_username": "student1",
    "student_name": "John Doe",
    "reason": "Going home for family function",
    "from_date": "2026-10-10",
    "to_date": "2026-10-15",
    "parent_status": "Pending",  # Options: Pending, Endorsed, Rejected
    "warden_status": "Pending"   # Options: Pending, Approved, Rejected
}

leaves_collection.insert_one(sample_leave)
print("Leaves collection seeded successfully!")