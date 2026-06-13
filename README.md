# Exam Seating & Invigilation Management System

## Project Overview
**Exam Seating** is a full-stack web application designed to automate and optimize the process of assigning exam seats to students and allocating invigilation duties to teachers in an educational institution. The system aims to eliminate the manual effort of creating seating charts by algorithmically distributing students across available classrooms, actively avoiding placing students writing the same exam directly next to each other to minimize conflicts and cheating. Additionally, it streamlines invigilation management by fairly assigning teachers to classrooms.

## Technology Stack
*   **Backend:** Python with **Flask** 
    *   **SQLAlchemy** for database modeling.
    *   **Pandas** for processing Excel files.
    *   **ReportLab / xlsxwriter** for generating PDF and Excel seating charts/reports.
*   **Frontend:** **React** (initialized with Vite)
    *   **Ant Design** (`antd`) for professional, responsive UI components.
    *   **React Router** for navigation.
    *   **Axios** for API calls.
*   **Database:** Relational database (managed via SQLAlchemy) handling models for Students, Teachers, Classrooms, Exams, Seats, Seating Allocations, and Invigilation Duties.

---

## Core Features

### 1. Student Management
*   **Bulk Upload:** Administrators can upload student records in bulk via `.xlsx` Excel files. The backend extracts the USN (University Seat Number) and Name, automatically skipping duplicates.
*   **Record Management:** View the list of all students and delete specific student records as needed.

### 2. Classroom Configuration & Auto-Seat Generation
*   **Dynamic Layouts:** When adding a classroom, you can specify exactly how it is laid out physically:
    *   Room Number
    *   Number of seats per bench (usually 2 or 3)
    *   Number of benches in the Left, Middle, and Right columns.
*   **Auto-Seat Generation:** Based on the configuration, the system automatically calculates the capacity and generates individual `Seat` records for every specific position on every bench in the room.

### 3. Exam & Timetable Management
*   **Timetable Upload:** You can upload an entire exam schedule via Excel. The system uses a parser to figure out the dates, sessions (Morning - `MN`, Afternoon - `AN`), subjects, and the branches associated with each exam.
*   **Manual Entry & Editing:** You can also manually add, update, or delete single exam entries, including assigning an exam to a specific semester, branch, and subject code.

### 4. Smart Seating Allocation Algorithm
*   **Conflict Prevention:** The core feature is the seating generation route. When triggered for a specific date and session, the algorithm attempts to assign students to seats in a way that minimizes adjacent students writing the same subject.
*   **Two Allocation Modes:**
    *   **Mixed Semesters:** The system gathers all students writing exams in that session, groups them by subject, and intelligently interleaves them. It places the first student of each subject at the first seat position, the next at the second position, etc., cycling through the subjects to maximize the distance between students taking the same paper.
    *   **Semester-Wise:** Allocates classrooms block-by-block based on the semester, then groups the students by subject within their specific semester block.
*   **Conflict Tracking:** After generation, the system returns a report detailing how many successful allocations were made and flags any "conflicts" (cases where it had no choice but to seat students taking the same exam on the same bench).

### 5. Teacher & Invigilation Management
*   **Teacher Roster:** Bulk upload teachers via Excel containing their Names, Initials, and Emails.
*   **Fair Invigilation Allocation:** The system can automatically assign teachers to rooms for specific exam sessions. The algorithm ensures global fairness by prioritizing teachers who currently have the fewest assigned duties.
*   **Manual Overrides:** Administrators can manually edit teacher assignments for any specific room/session.

### 6. Dedicated Portals (Student & Teacher)
*   **Student Portal:** A dedicated page where students can enter their USN and instantly find their exam room, seat number, and timetable.
*   **Teacher Portal:** A dedicated page where teachers can log in using their initials to view their upcoming invigilation duties, dates, sessions, and assigned rooms.

### 7. Reporting & Exports
*   The system can generate final seating charts in both **PDF** and **Excel (.xlsx)** formats, making it easy to print and display on notice boards or classroom doors.
*   It can also generate **Invigilation Duty Reports** in PDF format for record-keeping and distribution to the faculty.

---

## How it Works (The Workflow)

1.  **Setup the Infrastructure:** The admin logs into the system and inputs all the physical Classrooms along with their bench layouts.

2.  **Import the Data:** The admin uploads the `.xlsx` files containing the list of enrolled Students, the Exam Timetable, and the Teachers.

3.  **Generate Seating:** For a given day (e.g., `2026-06-08 Morning Session`), the admin triggers the "Generate Allocation" algorithm.

4.  **Backend Processing:** 
    *   The backend retrieves all exams happening in that session.
    *   It pulls the students belonging to those respective branches and semesters.
    *   It lists all available seats across all configured classrooms.
    *   It runs the interleaving algorithm to map students to specific seats while minimizing adjacencies for the same subject.
    *   It clears any old allocations for that session and saves the new ones to the database.

5.  **Assign Invigilators:** The admin triggers the invigilation assignment which fairly distributes available teachers to the used rooms.

6.  **Output & Access:** 
    *   Admin downloads PDF/Excel charts to physically distribute.
    *   Students use the **Student Portal** to check their specific seats online.
    *   Teachers use the **Teacher Portal** to verify their duty roster online.