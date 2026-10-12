# Exam Seating & Invigilation Management System

A full-stack web application that automates exam seating arrangements and invigilation duty allocation for educational institutions. It replaces manual seating charts with an intelligent algorithm that spreads students across classrooms and prevents students writing the same examination from sitting next to each other.

*Built as a DBMS academic project at St. Joseph Engineering College, Mangaluru.*

**Live Demo:** 
[automaticexamseating.netlify.app](https://automaticexamseating.netlify.app) 


| Admin Dashboard & Management | Seating Allocation & Invigilation |
| :---: | :---: |
| ![Project Overview 1](docs/screenshots/Project%20Overview%201.png) | ![Project Overview 2](docs/screenshots/Project%20Overview%202.png) |

---

## 📑 Table of Contents

- [Features](#-features)
  - [Admin Portal](#admin-portal)
  - [Student Portal](#student-portal)
  - [Teacher Portal](#teacher-portal)

- [Tech Stack](#-tech-stack)
- [Seating Algorithm](#-seating-algorithm)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation & Setup](#installation--setup)
- [Excel File Formats](#-excel-file-formats)
- [Database Design](#-database-design)
- [Author](#-author)



## ✨ Features

### Admin Portal
- **Student Management:** Bulk upload student lists (USN and name) from `.xlsx` spreadsheets. Duplicates and existing records are skipped automatically. View, filter, and delete records as needed.

- **Classroom Configuration:** Define room number, seats per bench (2 or 3), and number of benches in left, middle, and right columns. Individual seats with bench positions are auto-generated from physical room configurations.

- **Timetable Management:** Upload full exam schedules via Excel (dates, sessions `MN`/`AN`, subjects, branches, semester), or manually add, edit, and delete single exam records.

- **Smart Seating Allocation:** One-click automated seating allocation for any date and session, complete with instant conflict detection and room allocation reports.

- **Two Allocation Modes:**
  - *Mixed Semesters / Interleaved:* Alternates students between branches and subjects across bench positions to minimize adjacent peers writing the same paper.
  - *Semester-Wise:* Allocates classrooms block-by-block based on semester groups.

- **Invigilation Duty Allocation:** Automatically and fairly assigns faculty invigilators to occupied classrooms per exam session, balancing the workload across all teachers with manual reassignment options.

- **Reports & Downloads:** Export clean, printable seating charts in **PDF** and **Excel (.xlsx)** formats, plus full **Invigilation Duty Reports** for notice boards and faculty distribution.



### Student Portal
- Students can look up their specific seat by entering their **USN**.
- Instantly displays classroom room number, bench number, seat position, subject, date, and exam session.



### Teacher Portal
- Faculty members can enter their **initials** (e.g. `STS`, `DKS`) or name.
- View upcoming invigilation duties, assigned classroom numbers, dates, and session timings (`Morning` / `Afternoon`).



## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React (Vite), Ant Design (`antd`), React Router, Axios |
| **Backend** | Python, Flask, SQLAlchemy, Flask-CORS |
| **Data Processing** | Pandas, OpenPyXL (Excel imports) |
| **Reports** | ReportLab (PDF generation), xlsxwriter (Excel export) |
| **Database** | MySQL / TiDB Cloud |
| **Authentication** | JWT (JSON Web Tokens), Bcrypt |




## 🧠 Seating Algorithm

When seating allocation is triggered for an exam session, the backend:
1. **Queries Session Exams:** Retrieves all subjects scheduled on that date and session.

2. **Collects Eligible Students:** Pulls students belonging to the relevant departments and semesters.

3. **Maps Seat Coordinates:** Fetches all available benches and seat positions in configured classrooms.

4. **Interleaves Subjects:**
   - Groups students by exam subject.
   - Alternates placement across adjacent seats and benches so students sitting beside each other never write the same exam paper.

5. **Conflict Reporting:** Audits generated seating and generates a summary of allocations and any unavoidable adjacencies.

6. **Invigilation Fairness:** Tracks global duty counts so teachers with the fewest duties are assigned first.



## 📁 Project Structure

```text
Exam_Seating/
├── backend/
│   ├── app.py                  # Flask entry point & CORS configuration
│   ├── routes.py               # Core routes (Students, Classrooms, Exams, Seating)
│   ├── routes_teacher.py       # Teacher management & invigilation duty routes
│   ├── routes_auth.py          # Admin & teacher authentication routes
│   ├── models.py               # SQLAlchemy schema definitions
│   ├── config.py               # Database URI & environment configs
│   ├── auth_utils.py           # JWT token verification & Bcrypt helpers
│   └── requirements.txt        # Python backend dependencies
├── frontend/
│   ├── src/
│   │   ├── pages/              # Admin, Student Portal, Teacher Portal pages
│   │   ├── components/         # Shared UI components & layouts
│   │   ├── App.jsx             # React routing & application layout
│   │   └── main.jsx            # React root mount
│   ├── package.json            # Node.js dependencies & scripts
│   └── vite.config.js          # Vite build config
├── docs/
│   └── screenshots/            # Project overview images
├── .gitignore
└── README.md



## 🚀 Getting Started

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**
- **MySQL 8+** (or TiDB Cloud)


### 1. Clone the Repository

git clone https://github.com/nikhilapoojary/Exam_Seating.git
cd Exam_Seating


### 2. Set Up the Database
Create a MySQL database:

CREATE DATABASE exam_seating;


### 3. Run the Backend

cd backend
python -m venv venv

# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt


Create a `.env` file in `backend/`:
env_exxample:

DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=exam_seating
SECRET_KEY=your_secret_key_here


Start the Flask server:

python app.py

Backend will run at: `http://localhost:5000`


### 4. Run the Frontend

cd ../frontend
npm install
npm run dev

Open your browser at: `http://localhost:5173`



## 📊 Excel File Formats

### Sample Excel Templates

| 1. Student Excel Format | 2. Teacher Excel Format |
| :---: | :---: |
| ![Student Excel Format](docs/screenshots/Student_Excel_file.png) | ![Teacher Excel Format](docs/screenshots/Teacher_Excel_file.png) |
| **3. Timetable Excel Format** | **4. Classroom Excel Format** |
| ![Timetable Excel Format](docs/screenshots/TimeTable_Excel_file.png) | ![Classroom Excel Format](docs/screenshots/Classroom_Excel_file.png) |

---

## 🗄️ Database Design

The relational database models relationships between:
- **`STUDENT`**: USN, name, branch, semester.
- **`CLASSROOM`**: Room number, benches per column (left, middle, right), seats per bench.
- **`SEAT`**: Room ID, bench number, seat position.
- **`EXAM`**: Subject name, date, session (`FN`/`MN`/`AN`), branch, semester.
- **`SEATING_ALLOCATION`**: Foreign keys linking student, seat, and exam.
- **`TEACHER`**: Teacher ID, name, email, credentials.
- **`INVIGILATION_DUTY`**: Teacher ID, room ID, session key.



## 👤 Author

**Nikhil A. Poojary**
**Anjali R Rai**
**Shree Shetty** 
**Vinisha Dias**
**Archana Gangadharan**  
*B.E. Artificial Intelligence & Machine Learning*  
St. Joseph Engineering College, Mangaluru  


**-GitHub:**
   [@nikhilapoojary](https://github.com/nikhilapoojary)

