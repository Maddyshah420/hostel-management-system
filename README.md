# Hostel Management System (HMS)

A cloud-connected, role-based web application built with **Python Flask** and **MongoDB Atlas** to digitize residential hostel operations, two-tier outpass approvals, room allocations, maintenance tracking, dining schedules, and campus gate security.

## Key Features

- **Two-Tier Security Architecture:** Enforces a Master Admin Gateway (`Master_Login.html`) before exposing the institutional hub (`Master.html`) and role-specific logins (`login.html`), secured with salted `bcrypt` password hashing and server-side Flask session RBAC.
- **Six Dedicated Role Portals:**
  - **Student:** View notices, room/bed allocation, weekly mess menu, submit 1–5 star mess feedback, apply for leave, raise categorized room maintenance tickets, and track personal attendance and gate movement logs.
  - **Parent:** Monitor their linked child's room allocation, fee dues, and attendance history; digitally endorse or reject leave applications.
  - **Warden:** Register new students (auto-initializing a ₹50,000 fee record), manage notices, allocate rooms/beds with live vacancy checks, approve parent-endorsed leaves, update maintenance ticket lifecycles, mark daily attendance, and log gate entries.
  - **Trustee:** Read-only executive dashboard aggregating total fees collected, pending dues, campus bed occupancy, and active warden rosters.
  - **Mess Manager:** Edit rotating day-wise breakfast/meal schedules and monitor live student rating averages and reviews.
  - **Security Guard:** Record timestamped student and visitor check-in/check-out logs with real-time client-side search filtering.
- **Institutional Summary Report:** Dedicated `/hostel-report` view for Wardens and Trustees summarizing student rosters, fee collections, and leave statistics with print/PDF support.

## Tech Stack

- **Backend:** Python 3, Flask, PyMongo, bcrypt, python-dotenv
- **Database:** MongoDB Atlas (`HostelManagementSystem_DB` across 12 collections)
- **Frontend:** HTML5, CSS3, Jinja2 Templates, Vanilla JavaScript (responsive layout with inline SVGs)

## Project Structure

```text
hostel-management-system/
├── app.py
├── requirements.txt
├── .gitignore
├── static/
└── templates/
    ├── Master_Login.html
    ├── Master.html
    ├── login.html
    ├── student_dashboard.html
    ├── parent_dashboard.html
    ├── warden_dashboard.html
    ├── trustee_dashboard.html
    ├── mess_dashboard.html
    ├── security_dashboard.html
    └── hostel_report.html
```

## Local Setup

1. **Clone the repository**
   ```bash
   git clone [https://github.com/Maddyshah420/hostel-management-system.git](https://github.com/Maddyshah420/hostel-management-system.git)
   cd hostel-management-system
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   Create a `.env` file in the root directory:
   ```env
   MONGO_URI=your_mongodb_atlas_connection_string
   SECRET_KEY=your_flask_secret_key
   ```

5. **Run the application**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

## Author

**Madhav Shah** — B.Sc. Computer Science, DES Pune University