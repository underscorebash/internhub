# CampusIntern - Full-Stack College Internship Management System

A modern, full-stack **Internship Management System** built with **Python Flask**, **SQLite**, **HTML5**, **Vanilla CSS**, and **JavaScript**. Designed for colleges and universities to connect Students, Partner Companies, and Placement Cell Administrators.

---

## ✨ Features

- 🎓 **Student Role**:
  - Register & login securely.
  - Complete student profile (GPA, Department, Technical Skills, Bio).
  - Upload & download PDF/DOCX resumes.
  - Search & filter internships by keyword, job type (Full-time, Part-time, Remote), location, and stipend.
  - 1-Click Quick Apply with custom cover letter.
  - Visual Application Status Pipeline (`Submitted` ➔ `Reviewed` ➔ `Shortlisted` ➔ `Accepted` / `Rejected`) with company feedback notes.

- 🏢 **Company Role**:
  - Register company profile (Industry, Website, Location, Overview).
  - Post, edit, activate/close, or delete internship listings.
  - Review applicant list, candidate details, GPA, skills, and download attached student resumes.
  - Update candidate pipeline status with custom recruiter notes.

- 🛡️ **Admin Role**:
  - Real-time placement analytics overview (Total Students, Companies, Active Listings, Placements).
  - Student and Company user directory management & moderation.
  - Internship listing moderation and global application audit logs.

- ⚡ **Vercel Ready & Responsive**:
  - 100% responsive design for mobile phones, tablets, laptops, and desktops.
  - Pre-configured `vercel.json`, `requirements.txt`, and serverless `/tmp` SQLite auto-seeding.

---

## 🛠️ Project Structure

```text
.
├── app.py                   # Main Flask application & routes
├── config.py                # App configuration & Vercel environment detection
├── database.py              # SQLite database schema & helpers
├── seed.py                  # Initial demo database seeder
├── requirements.txt         # Python dependencies for deployment
├── vercel.json              # Vercel serverless deployment config
├── .vercelignore            # Vercel build exclusions
├── .gitignore               # Git exclusions
├── static/
│   ├── css/
│   │   ├── main.css         # Glassmorphism dark mode & tokens
│   │   └── dashboard.css    # Responsive dashboard layouts, tables, and pipeline
│   └── js/
│       └── main.js          # Mobile nav toggle, tab switcher, modal handlers
├── templates/
│   ├── base.html            # Core layout wrapper with navbar & toasts
│   ├── index.html           # Landing page & internship browser
│   ├── login.html           # Secure login page
│   ├── register.html        # Registration page (Student / Company)
│   ├── student_dashboard.html # Student dashboard & status tracker
│   ├── company_dashboard.html # Recruiter dashboard & applicant review
│   └── admin_dashboard.html   # Placement admin analytics & moderation
└── uploads/
    └── resumes/             # Student resume file storage
```

---

## 🚀 Local Setup Instructions

1. **Clone or copy the project folder**:
   ```bash
   cd Internship_Management_System_Final
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize & Seed the Database**:
   ```bash
   python seed.py
   ```

4. **Run the Flask application**:
   ```bash
   python app.py
   ```

5. Open your browser and navigate to `http://127.0.0.1:5000`

---

## 🔑 Default Demo Accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| **Student** | `alex@student.edu` | `student123` |
| **Company** | `hr@techcorp.com` | `company123` |
| **Admin** | `admin@college.edu` | `admin123` |

---

## 🌐 Deploy to Vercel

1. Push this repository to **GitHub**.
2. Go to [Vercel](https://vercel.com) and click **Add New Project**.
3. Import your GitHub repository.
4. Vercel will automatically detect `vercel.json` and deploy your Flask app serverlessly!
