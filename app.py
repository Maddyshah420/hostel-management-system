from bson.objectid import ObjectId
import os
from dotenv import load_dotenv
import smtplib
import threading
from email.message import EmailMessage

from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
import bcrypt
from bson.objectid import ObjectId
from datetime import datetime

load_dotenv()

app = Flask(import_name=__name__)
app.secret_key = "Appu2007"

# MongoDB Atlas Connection
client = MongoClient("mongodb+srv://maddyshah462_db_user:ICwAiZVYwV9Orm4K@cluster1.pcve4ja.mongodb.net/")
# Database & Collections
db = client["HostelManagementSystem_DB"]

users_collection = db["users"]
fees_collection = db["fees"]
leaves_collection = db["leaves"]
complaints_collection = db["complaints"]
allocations_collection = db["allocations"]
notices_collection = db["notices"]
rooms_collection = db["rooms"]
mess_menu_collection = db["mess_menu"]
mess_feedback_collection = db["mess_feedback"]
attendance_collection = db["attendance"]
visitors_collection = db["visitors"]
maintenance_collection = db["maintenance"]
mess_fees_collection = db["mess_fees"]

# Helper Functions
def safe_day_sort(x):
    val = x.get("day_no", 1)
    try:
        return int(val)
    except (ValueError, TypeError):
        return 999


def send_email(to_email, subject, body):
    sender = os.getenv("EMAIL_USER")
    password = os.getenv("EMAIL_PASS")

    if not sender or not password or not to_email:
        print("Email skipped: missing EMAIL_USER, EMAIL_PASS, or recipient email.")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)
        print(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        print("Email error:", e)
        return False


def send_email_async(to_email, subject, body):
    """Sends email in the background so your web page doesn't lag."""
    thread = threading.Thread(target=send_email, args=(to_email, subject, body))
    thread.start()


# 1. Master Admin Login
@app.route("/", methods=["GET", "POST"])
def master_login():
    error = None
    if request.method == "POST":
        username_input = request.form.get("username")
        password_input = request.form.get("password")

        user = users_collection.find_one({"username": username_input, "role": "admin"})

        if user and bcrypt.checkpw(password_input.encode("utf-8"), user["password"].encode("utf-8")):
            session["master_logged_in"] = True
            return redirect(url_for("home_page"))
        else:
            error = "Invalid Master Username or Password"

    return render_template("Master_Login.html", error=error)


# 2. Master Home Page
@app.route("/home")
def home_page():
    if not session.get("master_logged_in"):
        return redirect(url_for("master_login"))
    return render_template("Master.html")


# 3. Dynamic Portal Login
@app.route("/login/<role_type>", methods=["GET", "POST"])
def portal_login(role_type):
    if not session.get("master_logged_in"):
        return redirect(url_for("master_login"))

    valid_roles = ["student", "parent", "warden", "trustee", "mess", "security"]
    if role_type not in valid_roles:
        return redirect(url_for("home_page"))

    error = None
    if request.method == "POST":
        username_input = request.form.get("username")
        password_input = request.form.get("password")

        user = users_collection.find_one({"username": username_input, "role": role_type})

        if user and bcrypt.checkpw(password_input.encode("utf-8"), user["password"].encode("utf-8")):
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for(f"{role_type}_dashboard"))
        else:
            error = f"Invalid credentials for {role_type.capitalize()} Portal."

    return render_template("login.html", role=role_type.capitalize(), error=error)


# 4. Role Dashboards
@app.route("/student-dashboard")
def student_dashboard():
    if session.get("role") == "student":
        username = session["username"]
        fee_data = fees_collection.find_one({"username": username})
        leaves = list(leaves_collection.find({"student_username": username}))
        complaints = list(complaints_collection.find({"student_username": username}))
        maintenance_requests = list(maintenance_collection.find({"student_username": username}).sort("_id", -1))
        allocation = allocations_collection.find_one({"username": username})
        notices = list(notices_collection.find({}).sort("_id", -1))
        mess_menu = sorted(list(mess_menu_collection.find({})), key=safe_day_sort)
        attendance_records = list(attendance_collection.find({"student_username": username}).sort("date", -1))

        student_name = fee_data.get("student_name", username) if fee_data else username
        my_gate_logs = list(visitors_collection.find({"$or": [{"name": username}, {"name": student_name}]}).sort("_id", -1))

        pw_msg = session.pop("pw_msg", None)
        pw_type = session.pop("pw_type", None)

        return render_template(
            "student_dashboard.html",
            username=username,
            fee_data=fee_data,
            leaves=leaves,
            complaints=complaints,
            maintenance_requests=maintenance_requests,
            allocation=allocation,
            notices=notices,
            mess_menu=mess_menu,
            attendance_records=attendance_records,
            my_gate_logs=my_gate_logs,
            pw_msg=pw_msg,
            pw_type=pw_type
        )
    return redirect(url_for("portal_login", role_type="student"))


@app.route("/parent-dashboard")
def parent_dashboard():
    if session.get("role") == "parent":
        parent_username = session["username"]
        parent_user = users_collection.find_one({"username": parent_username})
        target_student = parent_user.get("child_username", "student1") if parent_user else "student1"

        fee_data = fees_collection.find_one({"username": target_student})
        allocation = allocations_collection.find_one({"username": target_student})
        leaves = list(leaves_collection.find({"student_username": target_student}))
        attendance_records = list(attendance_collection.find({"student_username": target_student}).sort("date", -1))

        return render_template(
            "parent_dashboard.html",
            username=parent_username,
            target_student=target_student,
            fee_data=fee_data,
            allocation=allocation,
            leaves=leaves,
            attendance_records=attendance_records
        )
    return redirect(url_for("portal_login", role_type="parent"))


@app.route("/warden-dashboard")
def warden_dashboard():
    if session.get("role") == "warden":
        rooms = list(rooms_collection.find({}))
        room_data = []

        # 1. Prepare room lists for the Occupancy chart
        room_labels = []
        room_occupied = []
        room_vacant = []

        for room in rooms:
            room_no = str(room.get("room_number") or room.get("room_no"))
            capacity = int(room.get("capacity", 0) or 0)
            allocations_in_room = list(allocations_collection.find({"room_no": room_no}))
            occupants_list = [f"{alloc.get('username')} (Bed {alloc.get('bed_no', 'N/A')})" for alloc in allocations_in_room]
            current_occupants = len(allocations_in_room)
            vacancy = max(0, capacity - current_occupants)

            room_data.append({
                "room_number": room_no,
                "capacity": capacity,
                "occupants": current_occupants,
                "vacancy": vacancy,
                "occupants_list": occupants_list
            })

            room_labels.append(f"Room {room_no}")
            room_occupied.append(current_occupants)
            room_vacant.append(vacancy)

        all_leaves = list(leaves_collection.find({}))
        all_complaints = list(complaints_collection.find({}))
        all_maintenance = list(maintenance_collection.find({}).sort("_id", -1))
        all_allocations = list(allocations_collection.find({}))
        all_notices = list(notices_collection.find({}).sort("_id", -1))
        all_mess_menu = sorted(list(mess_menu_collection.find({})), key=safe_day_sort)
        all_feedback = list(mess_feedback_collection.find({}))
        all_fees = list(fees_collection.find({}))
        students = list(users_collection.find({"role": "student"}))
        attendance_logs = list(attendance_collection.find({}).sort("date", -1))
        all_visitors = list(visitors_collection.find({}).sort("_id", -1))

        # 2. Calculate fee totals for the Fee Collection chart
        total_paid = sum(int(fee.get("paid_fee", 0) or 0) for fee in all_fees)
        total_due = sum(int(fee.get("due_fee", 0) or 0) for fee in all_fees)

        # Monthly Mess Fees Summary for Warden Oversight
        selected_month = request.args.get("month") or datetime.now().strftime("%Y-%m")
        try:
            month_label = datetime.strptime(selected_month, "%Y-%m").strftime("%B %Y")
        except ValueError:
            selected_month = datetime.now().strftime("%Y-%m")
            month_label = datetime.now().strftime("%B %Y")

        monthly_mess_fees = list(mess_fees_collection.find({"month": selected_month}).sort("student_name", 1))
        mess_total_billed = sum(int(item.get("monthly_fee", 0)) for item in monthly_mess_fees)
        mess_collected = sum(int(item.get("paid_amount", 0)) for item in monthly_mess_fees)
        mess_pending = sum(int(item.get("due_amount", 0)) for item in monthly_mess_fees)
        mess_paid_count = sum(1 for item in monthly_mess_fees if item.get("status") == "Paid")

        today_date = datetime.now().strftime("%Y-%m-%d")
        approved_leaves = [
            {
                "username": str(lv.get("username") or lv.get("student_username") or "").strip(),
                "student_name": str(lv.get("student_name") or "").strip(),
                "from_date": str(lv.get("from_date") or "").strip(),
                "to_date": str(lv.get("to_date") or "").strip(),
                "reason": str(lv.get("reason") or "Approved Leave").strip()
            }
            for lv in all_leaves
            if lv.get("warden_status") == "Approved"
        ]

        return render_template(
            "warden_dashboard.html",
            username=session["username"],
            all_leaves=all_leaves,
            all_complaints=all_complaints,
            all_maintenance=all_maintenance,
            all_allocations=all_allocations,
            rooms=room_data,
            all_notices=all_notices,
            all_mess_menu=all_mess_menu,
            all_feedback=all_feedback,
            all_fees=all_fees,
            students=students,
            attendance_logs=attendance_logs,
            all_visitors=all_visitors,
            total_paid=total_paid,
            total_due=total_due,
            room_labels=room_labels,
            room_occupied=room_occupied,
            room_vacant=room_vacant,
            selected_month = selected_month,
            month_label = month_label,
            monthly_mess_fees = monthly_mess_fees,
            mess_total_billed = mess_total_billed,
            mess_collected = mess_collected,
            mess_pending = mess_pending,
            mess_paid_count = mess_paid_count,
            today_date = today_date,
            approved_leaves = approved_leaves
            )


    return redirect(url_for("portal_login", role_type="warden"))

@app.route("/warden/students")
def warden_students():
    if session.get("role") != "warden":
        return redirect(url_for("portal_login", role_type="warden"))

    students = list(users_collection.find({"role": "student"}).sort("student_name", 1))
    allocations = list(allocations_collection.find({}))
    alloc_map = {a["username"]: a for a in allocations}

    # Build room occupancy list (same structure used on the main dashboard)
    raw_rooms = list(rooms_collection.find({}).sort("room_number", 1))
    rooms = []
    for r in raw_rooms:
        r_no = str(r.get("room_number", ""))
        cap = int(r.get("capacity", 0))
        room_allocs = [a for a in allocations if str(a.get("room_no", "")) == r_no]
        occ_list = [f"{a.get('username')} (Bed {a.get('bed_no')})" for a in room_allocs]
        occ_count = len(room_allocs)
        rooms.append({
            "room_number": r_no,
            "capacity": cap,
            "occupants": occ_count,
            "occupants_list": occ_list,
            "vacancy": max(cap - occ_count, 0)
        })

    return render_template(
        "warden_students.html",
        username=session["username"],
        students=students,
        alloc_map=alloc_map,
        rooms=rooms
    )


@app.route("/warden/finance")
def warden_finance():
    if session.get("role") != "warden":
        return redirect(url_for("portal_login", role_type="warden"))

    all_fees = list(fees_collection.find({}).sort("student_name", 1))
    all_mess_menu = list(mess_menu_collection.find({}))
    all_feedback = list(mess_feedback_collection.find({}).sort("_id", -1))
    all_visitors = list(visitors_collection.find({}).sort("_id", -1))

    # Monthly Mess Fees Summary
    selected_month = request.args.get("month") or datetime.now().strftime("%Y-%m")
    try:
        month_label = datetime.strptime(selected_month, "%Y-%m").strftime("%B %Y")
    except ValueError:
        selected_month = datetime.now().strftime("%Y-%m")
        month_label = datetime.now().strftime("%B %Y")

    monthly_mess_fees = list(mess_fees_collection.find({"month": selected_month}).sort("student_name", 1))
    mess_total_billed = sum(int(item.get("monthly_fee", 0)) for item in monthly_mess_fees)
    mess_collected = sum(int(item.get("paid_amount", 0)) for item in monthly_mess_fees)
    mess_pending = sum(int(item.get("due_amount", 0)) for item in monthly_mess_fees)
    mess_paid_count = sum(1 for item in monthly_mess_fees if item.get("status") == "Paid")

    return render_template(
        "warden_finance.html",
        username=session["username"],
        all_fees=all_fees,
        all_mess_menu=all_mess_menu,
        all_feedback=all_feedback,
        all_visitors=all_visitors,
        selected_month=selected_month,
        month_label=month_label,
        monthly_mess_fees=monthly_mess_fees,
        mess_total_billed=mess_total_billed,
        mess_collected=mess_collected,
        mess_pending=mess_pending,
        mess_paid_count=mess_paid_count
    )


@app.route("/trustee-dashboard")
def trustee_dashboard():
    if session.get("role") == "trustee":
        all_fees = list(fees_collection.find({}))
        wardens = list(users_collection.find({"role": "warden"}))

        # 1. Calculate fee totals for the Fee Collection chart
        total_paid = sum(int(fee.get("paid_fee", 0) or 0) for fee in all_fees)
        total_due = sum(int(fee.get("due_fee", 0) or 0) for fee in all_fees)

        rooms = list(rooms_collection.find({}))
        room_data = []

        # 2. Prepare room lists for the Occupancy chart
        room_labels = []
        room_occupied = []
        room_vacant = []

        for room in rooms:
            room_no = str(room.get("room_number") or room.get("room_no"))
            capacity = int(room.get("capacity", 0) or 0)
            allocations_in_room = list(allocations_collection.find({"room_no": room_no}))
            occupants_list = [f"{alloc.get('username')} (Bed {alloc.get('bed_no', 'N/A')})" for alloc in allocations_in_room]
            current_occupants = len(allocations_in_room)
            vacancy = max(0, capacity - current_occupants)

            room_data.append({
                "room_number": room_no,
                "capacity": capacity,
                "occupants": current_occupants,
                "vacancy": vacancy,
                "occupants_list": occupants_list
            })

            room_labels.append(f"Room {room_no}")
            room_occupied.append(current_occupants)
            room_vacant.append(vacancy)

        attendance_logs = list(attendance_collection.find({}).sort("date", -1))

        return render_template(
            "trustee_dashboard.html",
            username=session["username"],
            all_fees=all_fees,
            rooms=room_data,
            attendance_logs=attendance_logs,
            wardens=wardens,
            total_paid=total_paid,
            total_due=total_due,
            room_labels=room_labels,
            room_occupied=room_occupied,
            room_vacant=room_vacant
        )

    return redirect(url_for("portal_login", role_type="trustee"))


@app.route("/mess-dashboard")
def mess_dashboard():
    if session.get("role") != "mess":
        return redirect(url_for("portal_login", role_type="mess"))

    # Default to current YYYY-MM or read from ?month=YYYY-MM
    selected_month = request.args.get("month") or datetime.now().strftime("%Y-%m")
    try:
        month_label = datetime.strptime(selected_month, "%Y-%m").strftime("%B %Y")
    except ValueError:
        selected_month = datetime.now().strftime("%Y-%m")
        month_label = datetime.now().strftime("%B %Y")

    # Sort weekly menu safely without external helper dependencies
    day_order = {
        "Monday": 1, "Tuesday": 2, "Wednesday": 3,
        "Thursday": 4, "Friday": 5, "Saturday": 6, "Sunday": 7
    }
    menu_list = sorted(
        list(mess_menu_collection.find({})),
        key=lambda m: day_order.get(m.get("day_name", ""), 99)
    )

    # Fetch from your actual mess_feedback_collection
    feedback_list = list(mess_feedback_collection.find({}).sort("_id", -1))

    # Fetch monthly mess fee records for the selected month
    monthly_mess_fees = list(mess_fees_collection.find({"month": selected_month}).sort("student_name", 1))

    mess_total_billed = sum(int(item.get("monthly_fee", 0)) for item in monthly_mess_fees)
    mess_collected = sum(int(item.get("paid_amount", 0)) for item in monthly_mess_fees)
    mess_pending = sum(int(item.get("due_amount", 0)) for item in monthly_mess_fees)
    mess_paid_count = sum(1 for item in monthly_mess_fees if item.get("status") == "Paid")

    return render_template(
        "mess_dashboard.html",
        username=session["username"],
        mess_menu=menu_list,
        all_mess_menu=menu_list,
        feedbacks=feedback_list,
        mess_feedback=feedback_list,
        all_feedback=feedback_list,
        selected_month=selected_month,
        month_label=month_label,
        monthly_mess_fees=monthly_mess_fees,
        mess_total_billed=mess_total_billed,
        mess_collected=mess_collected,
        mess_pending=mess_pending,
        mess_paid_count=mess_paid_count
    )


@app.route("/mess/generate-fees", methods=["POST"])
def generate_monthly_mess_fees():
    if session.get("role") != "mess":
        return redirect(url_for("portal_login", role_type="mess"))

    month = request.form.get("month") or datetime.now().strftime("%Y-%m")
    rate = int(request.form.get("monthly_rate") or 3500)
    month_label = datetime.strptime(month, "%Y-%m").strftime("%B %Y")

    students = list(users_collection.find({"role": "student"}))
    for stu in students:
        username = stu["username"]
        student_name = stu.get("student_name") or username

        # Only insert if a record for this student & month does not exist yet
        existing = mess_fees_collection.find_one({"username": username, "month": month})
        if not existing:
            mess_fees_collection.insert_one({
                "username": username,
                "student_name": student_name,
                "month": month,
                "month_label": month_label,
                "monthly_fee": rate,
                "paid_amount": 0,
                "due_amount": rate,
                "status": "Pending",
                "updated_by": session.get("username")
            })

    return redirect(url_for("mess_dashboard", month=month) + "#mess-fees")


@app.route("/mess/mark-fee-paid/<fee_id>", methods=["POST"])
def mark_mess_fee_paid(fee_id):
    if session.get("role") != "mess":
        return redirect(url_for("portal_login", role_type="mess"))

    record = mess_fees_collection.find_one({"_id": ObjectId(fee_id)})
    if record:
        full_amount = int(record.get("monthly_fee", 0))
        mess_fees_collection.update_one(
            {"_id": ObjectId(fee_id)},
            {"$set": {
                "paid_amount": full_amount,
                "due_amount": 0,
                "status": "Paid",
                "paid_date": datetime.now().strftime("%d %b %Y"),
                "updated_by": session.get("username")
            }}
        )
        return redirect(url_for("mess_dashboard", month=record.get("month")) + "#mess-fees")

    return redirect(url_for("mess_dashboard"))


@app.route("/security-dashboard")
def security_dashboard():
    if session.get("role") == "security":
        all_visitors = list(visitors_collection.find({}).sort("_id", -1))
        return render_template(
            "security_dashboard.html",
            username=session["username"],
            all_visitors=all_visitors
        )
    return redirect(url_for("portal_login", role_type="security"))


# 5. Institutional Hostel Summary Report (Warden & Trustee)
@app.route("/hostel-report")
def hostel_report():
    if "username" not in session or session.get("role") not in ["warden", "trustee"]:
        return redirect(url_for("home_page"))

    students = list(users_collection.find({"role": "student"}))
    total_students = len(students)

    all_fees = list(fees_collection.find({}))
    total_fee_amount = 0
    total_paid_amount = 0
    total_due_amount = 0
    paid_students = 0
    pending_students = 0

    for fee in all_fees:
        total_fee_amount += int(fee.get("total_fee", 0))
        total_paid_amount += int(fee.get("paid_fee", 0))
        total_due_amount += int(fee.get("due_fee", 0))

        if fee.get("status") == "Paid":
            paid_students += 1
        else:
            pending_students += 1

    all_leaves = list(leaves_collection.find({}))
    total_leaves = len(all_leaves)
    approved_leaves = 0
    pending_leaves = 0
    rejected_leaves = 0

    for leave in all_leaves:
        p_status = leave.get("parent_status", "Pending")
        w_status = leave.get("warden_status", "Pending")

        if w_status == "Approved":
            approved_leaves += 1
        elif p_status == "Rejected" or w_status == "Rejected":
            rejected_leaves += 1
        else:
            pending_leaves += 1

    report_date = datetime.now().strftime("%d %B %Y, %I:%M %p")

    return render_template(
        "hostel_report.html",
        username=session.get("username"),
        role=session.get("role"),
        report_date=report_date,
        students=students,
        total_students=total_students,
        all_fees=all_fees,
        total_fee_amount=total_fee_amount,
        total_paid_amount=total_paid_amount,
        total_due_amount=total_due_amount,
        paid_students=paid_students,
        pending_students=pending_students,
        all_leaves=all_leaves,
        total_leaves=total_leaves,
        approved_leaves=approved_leaves,
        pending_leaves=pending_leaves,
        rejected_leaves=rejected_leaves
    )


# 6. Action Routes
@app.route("/warden/post-notice", methods=["POST"])
def post_notice():
    if session.get("role") == "warden":
        title = request.form.get("title")
        content = request.form.get("content")
        if title and content:
            notices_collection.insert_one({
                "title": title,
                "content": content,
                "date": datetime.now().strftime("%d %b %Y, %I:%M %p"),
                "warden_username": session.get("username")
            })
    return redirect(url_for("warden_dashboard"))


@app.route("/warden/delete-notice/<notice_id>", methods=["POST"])
def delete_notice(notice_id):
    if session.get("role") == "warden":
        notices_collection.delete_one({"_id": ObjectId(notice_id)})
    return redirect(url_for("warden_dashboard"))


@app.route("/warden/update-mess", methods=["POST"])
def update_mess_menu():
    if session.get("role") in ["warden", "mess"]:
        day_no = request.form.get("day_no")
        day_name = request.form.get("day_name")
        breakfast = request.form.get("breakfast")
        meal = request.form.get("meal")
        if day_no:
            mess_menu_collection.update_one(
                {"day_no": str(day_no)},
                {"$set": {"day_name": day_name, "breakfast": breakfast, "meal": meal}},
                upsert=True
            )
        return redirect(url_for(f"{session.get('role')}_dashboard"))
    return redirect(url_for("master_login"))


@app.route("/submit-mess-feedback", methods=["POST"])
def submit_mess_feedback():
    if session.get("role") == "student":
        rating = request.form.get("rating")
        comments = request.form.get("comments")
        username = session["username"]
        fee_record = fees_collection.find_one({"username": username})
        student_name = fee_record["student_name"] if fee_record else username

        mess_feedback_collection.insert_one({
            "student_username": username,
            "student_name": student_name,
            "rating": rating,
            "comments": comments,
            "date": datetime.now().strftime("%d %b %Y, %I:%M %p")
        })
    return redirect(url_for("student_dashboard"))


@app.route("/submit-leave", methods=["POST"])
def submit_leave():
    if session.get("role") == "student":
        reason = request.form.get("reason")
        from_date = request.form.get("from_date")
        to_date = request.form.get("to_date")
        custom_name = request.form.get("student_name")
        fee_record = fees_collection.find_one({"username": session["username"]})

        if custom_name:
            student_name = custom_name
        elif fee_record:
            student_name = fee_record.get("student_name", session["username"])
        else:
            student_name = session["username"]

        leaves_collection.insert_one({
            "student_username": session["username"],
            "student_name": student_name,
            "reason": reason,
            "from_date": from_date,
            "to_date": to_date,
            "parent_status": "Pending",
            "warden_status": "Pending"
        })

        parent = users_collection.find_one({
            "role": "parent",
            "child_username": session["username"]
        })
        if parent and parent.get("email"):
            send_email_async(
                to_email=parent["email"],
                subject="Action Required: Leave Endorsement - Hostel Management System",
                body=(
                    f"Hello {parent.get('username', 'Parent')},\n\n"
                    f"{student_name} ({session['username']}) has applied for a hostel leave/outpass.\n"
                    f"From: {from_date}\n"
                    f"To: {to_date}\n"
                    f"Reason: {reason}\n\n"
                    "Please log in to the Parent Portal to endorse or reject this request."
                )
            )

    return redirect(url_for("student_dashboard"))


@app.route("/parent-action/<leave_id>/<action>", methods=["POST"])
def parent_action(leave_id, action):
    if session.get("role") == "parent":
        new_status = "Endorsed" if action == "endorse" else "Rejected"
        leaves_collection.update_one({"_id": ObjectId(leave_id)}, {"$set": {"parent_status": new_status}})
    return redirect(url_for("parent_dashboard"))


@app.route("/warden-action/<leave_id>/<action>", methods=["POST"])
def warden_action(leave_id, action):
    if session.get("role") == "warden":
        new_status = "Approved" if action == "approve" else "Rejected"
        leave_doc = leaves_collection.find_one({"_id": ObjectId(leave_id)})

        if leave_doc:
            leaves_collection.update_one(
                {"_id": ObjectId(leave_id)},
                {"$set": {"warden_status": new_status}}
            )

            student = users_collection.find_one({
                "role": "student",
                "username": leave_doc.get("student_username")
            })
            if student and student.get("email"):
                student_name = leave_doc.get("student_name", student.get("username", "Student"))
                send_email_async(
                    to_email=student["email"],
                    subject=f"Leave Request {new_status} - Hostel Management System",
                    body=(
                        f"Hello {student_name},\n\n"
                        f"Your leave request from {leave_doc.get('from_date')} to {leave_doc.get('to_date')} "
                        f"(Reason: {leave_doc.get('reason')}) has been {new_status} by the Warden.\n\n"
                        "Regards,\nHostel Management System"
                    )
                )

    return redirect(url_for("warden_dashboard"))


@app.route("/submit-complaint", methods=["POST"])
def submit_complaint():
    if session.get("role") == "student":
        category = request.form.get("category")
        description = request.form.get("description")
        custom_name = request.form.get("student_name")
        fee_record = fees_collection.find_one({"username": session["username"]})
        if custom_name:
            student_name = custom_name
        elif fee_record:
            student_name = fee_record.get("student_name", session["username"])
        else:
            student_name = session["username"]

        complaints_collection.insert_one({
            "student_username": session["username"],
            "student_name": student_name,
            "category": category,
            "description": description,
            "status": "Pending"
        })
    return redirect(url_for("student_dashboard"))


@app.route("/warden-complaint-action/<complaint_id>/<action>", methods=["POST"])
def warden_complaint_action(complaint_id, action):
    if session.get("role") == "warden":
        new_status = "Resolved" if action == "resolve" else "In Progress"
        complaints_collection.update_one({"_id": ObjectId(complaint_id)}, {"$set": {"status": new_status}})
    return redirect(url_for("warden_dashboard"))


@app.route("/submit-maintenance", methods=["POST"])
def submit_maintenance():
    if session.get("role") == "student":
        issue_type = request.form.get("issue_type")
        room_no = request.form.get("room_no")
        description = request.form.get("description")
        username = session["username"]
        fee_record = fees_collection.find_one({"username": username})
        student_name = fee_record["student_name"] if fee_record else username

        maintenance_collection.insert_one({
            "student_username": username,
            "student_name": student_name,
            "room_no": room_no,
            "issue_type": issue_type,
            "description": description,
            "status": "Pending",
            "date": datetime.now().strftime("%d %b %Y, %I:%M %p")
        })
    return redirect(url_for("student_dashboard"))


@app.route("/warden-maintenance-action/<maintenance_id>/<action>", methods=["POST"])
def warden_maintenance_action(maintenance_id, action):
    if session.get("role") == "warden":
        new_status = "Resolved" if action == "resolve" else "In Progress"
        maintenance_collection.update_one(
            {"_id": ObjectId(maintenance_id)},
            {"$set": {"status": new_status, "handled_by": session.get("username")}}
        )
    return redirect(url_for("warden_dashboard"))


@app.route("/allocate-room", methods=["POST"])
def allocate_room():
    if session.get("role") != "warden":
        return redirect(url_for("portal_login", role_type="warden"))

    username = request.form.get("username")
    room_no = request.form.get("room_no").strip()
    bed_no = request.form.get("bed_no").strip().upper()

    room = rooms_collection.find_one({"$or": [{"room_number": room_no}, {"room_no": room_no}]})
    if room:
        capacity = int(room.get("capacity", 0))
        current_occupants = allocations_collection.count_documents({"room_no": room_no})
        existing_allocation = allocations_collection.find_one({"username": username})

        if current_occupants < capacity or existing_allocation:
            if existing_allocation:
                allocations_collection.update_one({"username": username}, {"$set": {"room_no": room_no, "bed_no": bed_no}})
            else:
                allocations_collection.insert_one({"username": username, "room_no": room_no, "bed_no": bed_no})

    return redirect(url_for("warden_dashboard"))


@app.route("/warden-add-student", methods=["POST"])
def warden_add_student():
    if session.get("role") != "warden":
        return redirect(url_for("portal_login", role_type="warden"))

    username = request.form.get("username").strip()
    student_name = request.form.get("student_name").strip()
    password = request.form.get("password")

    existing_user = users_collection.find_one({"username": username})
    if not existing_user:
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        users_collection.insert_one({"username": username, "student_name": student_name, "password": hashed_password, "role": "student"})
        fees_collection.insert_one({"username": username, "student_name": student_name, "total_fee": 50000, "paid_fee": 0, "due_fee": 50000, "status": "Pending"})

    return redirect(url_for("warden_dashboard"))


@app.route("/warden/mark-attendance", methods=["POST"])
def mark_attendance():
    if session.get("role") == "warden":
        date = request.form.get("date")
        students = list(users_collection.find({"role": "student"}))
        for student in students:
            username = student["username"]
            student_name = student.get("student_name") or username
            status = request.form.get(f"status_{username}")
            if status:
                attendance_collection.update_one(
                    {"student_username": username, "date": date},
                    {"$set": {
                        "student_name": student_name,
                        "status": status,
                        "marked_by": session.get("username")
                    }},
                    upsert=True
                )

                # Send safety alert email if student is marked Absent
                if status == "Absent":
                    parent = users_collection.find_one({
                        "role": "parent",
                        "child_username": username
                    })
                    if parent and parent.get("email"):
                        send_email_async(
                            to_email=parent["email"],
                            subject=f"Attendance Alert: {student_name} Marked Absent - HMS",
                            body=(
                                f"Hello {parent.get('username', 'Parent')},\n\n"
                                f"This is an automated safety alert from the Hostel Management System.\n"
                                f"{student_name} ({username}) was marked ABSENT during hostel roll call on {date}.\n\n"
                                f"Marked by: Warden {session.get('username')}\n"
                                "Please contact the hostel warden if this was unexpected."
                            )
                        )
    return redirect(url_for("warden_dashboard"))


@app.route("/log-gate", methods=["POST"])
def log_gate():
    role = session.get("role")
    if role in ["warden", "security"]:
        name = (request.form.get("name") or "").strip()
        log_type = request.form.get("log_type")
        purpose = request.form.get("purpose")
        action = request.form.get("action")
        timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")

        visitors_collection.insert_one({
            "name": name,
            "log_type": log_type,
            "purpose": purpose,
            "action": action,
            "timestamp": timestamp,
            "warden_username": session.get("username"),
            "logged_by": session.get("username")
        })

        # Email linked parent when a student checks out or checks in at the gate
        if log_type == "Student" and name:
            target_username = None
            clean_lower = name.lower()

            for stu in users_collection.find({"role": "student"}):
                if clean_lower in (
                    (stu.get("username") or "").lower(),
                    (stu.get("student_name") or "").lower()
                ):
                    target_username = stu["username"]
                    break

            if not target_username:
                for fee in fees_collection.find({}):
                    if (fee.get("student_name") or "").lower() == clean_lower:
                        target_username = fee.get("username")
                        break

            if target_username:
                parent = users_collection.find_one({
                    "role": "parent",
                    "child_username": target_username
                })
                if parent and parent.get("email"):
                    send_email_async(
                        to_email=parent["email"],
                        subject=f"Gate Security Alert: {name} ({action}) - HMS",
                        body=(
                            f"Hello {parent.get('username', 'Parent')},\n\n"
                            f"A hostel gate activity was recorded for {name} ({target_username}):\n"
                            f"Action: {action}\n"
                            f"Time: {timestamp}\n"
                            f"Purpose: {purpose}\n"
                            f"Logged by: {session.get('username')} ({role.capitalize()})\n\n"
                            "Regards,\nHostel Management System"
                        )
                    )

        if role == "security":
            return redirect(url_for("security_dashboard"))
    return redirect(url_for("warden_dashboard"))

@app.route("/change-password", methods=["POST"])
def change_password():
    if session.get("role") != "student":
        return redirect(url_for("portal_login", role_type="student"))

    username = session["username"]
    current_password = request.form.get("current_password") or ""
    new_password = request.form.get("new_password") or ""
    confirm_password = request.form.get("confirm_password") or ""

    if not current_password or not new_password or not confirm_password:
        session["pw_msg"] = "Please fill in all password fields."
        session["pw_type"] = "error"
        return redirect(url_for("student_dashboard") + "#account-security")

    if len(new_password) < 6:
        session["pw_msg"] = "New password must be at least 6 characters long."
        session["pw_type"] = "error"
        return redirect(url_for("student_dashboard") + "#account-security")

    if new_password != confirm_password:
        session["pw_msg"] = "New password and confirmation do not match."
        session["pw_type"] = "error"
        return redirect(url_for("student_dashboard") + "#account-security")

    if current_password == new_password:
        session["pw_msg"] = "New password must be different from your current password."
        session["pw_type"] = "error"
        return redirect(url_for("student_dashboard") + "#account-security")

    user = users_collection.find_one({"username": username, "role": "student"})
    if not user or not bcrypt.checkpw(current_password.encode("utf-8"), user["password"].encode("utf-8")):
        session["pw_msg"] = "Current password is incorrect."
        session["pw_type"] = "error"
        return redirect(url_for("student_dashboard") + "#account-security")

    # Hash and save the new password in MongoDB
    hashed_password = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"password": hashed_password}}
    )

    # Send security confirmation email in the background if email is on file
    if user.get("email"):
        timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")
        send_email_async(
            to_email=user["email"],
            subject="Security Alert: Password Changed - Hostel Management System",
            body=(
                f"Hello {user.get('student_name') or username},\n\n"
                f"Your Student Portal password was successfully updated on {timestamp}.\n\n"
                "If you did not make this change, please contact the Hostel Warden immediately.\n\n"
                "Regards,\nHostel Management System"
            )
        )

    session["pw_msg"] = "Password updated successfully!"
    session["pw_type"] = "success"
    return redirect(url_for("student_dashboard") + "#account-security")

@app.route("/receipt/<fee_type>/<fee_id>")
def fee_receipt(fee_type, fee_id):
    if "role" not in session:
        return redirect(url_for("home"))

    try:
        oid = ObjectId(fee_id)
    except Exception:
        return "Invalid receipt ID", 404

    if fee_type == "mess":
        record = mess_fees_collection.find_one({"_id": oid})
        if not record:
            return "Receipt not found", 404
        receipt_data = {
            "receipt_no": f"MESS-{str(record['_id'])[-6:].upper()}",
            "category": f"Monthly Mess Fee ({record.get('month_label', record.get('month', ''))})",
            "student_name": record.get("student_name") or record.get("username", ""),
            "username": record.get("username", ""),
            "total_amount": int(record.get("monthly_fee", 0)),
            "paid_amount": int(record.get("paid_amount", 0)),
            "due_amount": int(record.get("due_amount", 0)),
            "status": record.get("status", "Pending"),
            "paid_date": record.get("paid_date") or datetime.now().strftime("%d %b %Y")
        }
    elif fee_type == "hostel":
        record = fees_collection.find_one({"_id": oid})
        if not record:
            return "Receipt not found", 404
        receipt_data = {
            "receipt_no": f"HST-{str(record['_id'])[-6:].upper()}",
            "category": "Annual Hostel Accommodation Fee",
            "student_name": record.get("student_name") or record.get("username", ""),
            "username": record.get("username", ""),
            "total_amount": int(record.get("total_fee", 0)),
            "paid_amount": int(record.get("paid_fee", 0)),
            "due_amount": int(record.get("due_fee", 0)),
            "status": record.get("status", "Pending"),
            "paid_date": record.get("paid_date") or datetime.now().strftime("%d %b %Y")
        }
    else:
        return "Invalid receipt type", 400

    # Restrict students to viewing only their own receipts
    if session.get("role") == "student" and session.get("username") != receipt_data["username"]:
        return redirect(url_for("student_dashboard"))

    return render_template("fee_receipt.html", receipt=receipt_data)

@app.route("/pay-hostel-fee/<fee_id>", methods=["POST"])
def pay_hostel_fee(fee_id):
    if session.get("role") not in ("parent", "student", "warden"):
        return redirect(url_for("home"))

    try:
        oid = ObjectId(fee_id)
    except Exception:
        return redirect(request.referrer or url_for("home"))

    record = fees_collection.find_one({"_id": oid})
    if not record:
        return redirect(request.referrer or url_for("home"))

    total_fee = int(record.get("total_fee", 0))
    current_paid = int(record.get("paid_fee", 0))
    current_due = int(record.get("due_fee", max(total_fee - current_paid, 0)))

    if current_due <= 0:
        return redirect(request.referrer or url_for("home"))

    # Read custom installment amount or default to full remaining due
    raw_amount = (request.form.get("pay_amount") or "").strip()
    try:
        pay_amount = int(raw_amount) if raw_amount else current_due
    except ValueError:
        pay_amount = current_due

    # Clamp payment between ₹1 and current_due
    pay_amount = max(1, min(pay_amount, current_due))

    new_paid = current_paid + pay_amount
    new_due = max(total_fee - new_paid, 0)
    new_status = "Paid" if new_due == 0 else "Pending"

    fees_collection.update_one(
        {"_id": oid},
        {"$set": {
            "paid_fee": new_paid,
            "due_fee": new_due,
            "status": new_status,
            "paid_date": datetime.now().strftime("%d %b %Y"),
            "updated_by": session.get("username")
        }}
    )

    return redirect(request.referrer or url_for("home"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("master_login"))


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)