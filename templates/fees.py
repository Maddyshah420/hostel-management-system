from pymongo import MongoClient

client = MongoClient("mongodb+srv://maddyshah462_db_user:ICwAiZVYwV9Orm4K@cluster1.pcve4ja.mongodb.net/")
db = client["HostelManagementSystem_DB"]
fees_collection = db["fees"]

# Clear old records and insert sample fee data
fees_collection.delete_many({})

sample_fees = [
    {
        "username": "student1",
        "student_name": "Madhav Shah",
        "total_fee": 65000,
        "paid_fee": 65000,
        "due_fee": 0,
        "status": "Pending",
        "history": [
            {"date": "2026-06-15", "amount": 45000, "txn_id": "TXN984321"},
            {"date": "2026-08-10", "amount": 20000, "txn_id": "TXN654321"}
        ]
    },
    {
        "username": "student2",
        "student_name": "Yash Supekar",
        "total_fee": 75000,
        "paid_fee": 75000,
        "due_fee": 0,
        "status": "Paid",
        "history": [
            {"date": "2026-06-10", "amount": 75000, "txn_id": "TXN123456"}
        ]
    }
]

fees_collection.insert_many(sample_fees)
print("Fee collection seeded successfully!")