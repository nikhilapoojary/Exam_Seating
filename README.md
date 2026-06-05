Viewed README.md:1-3
Listed directory Exam_Seating
Viewed routes.py:1-800
Viewed models.py:1-139
Listed directory backend
Listed directory frontend
Viewed package.json:1-32
Viewed README.md:1-17

Based on an analysis of the codebase, here is a complete description of your **Exam Seating** project, its features, and how it works.

### **Project Overview**
**Exam Seating** is a full-stack web application designed to automate and optimize the process of assigning exam seats to students in an educational institution. The system aims to eliminate the manual effort of creating seating charts by algorithmically distributing students across available classrooms, actively avoiding placing students writing the same exam directly next to each other to minimize conflicts and cheating. 

### **Technology Stack**
*   **Backend:** Python with **Flask** (using **SQLAlchemy** for database modeling, **Pandas** for processing Excel files, and **ReportLab/xlsxwriter** for generating PDF and Excel seating charts).
*   **Frontend:** **React** (initialized with Vite), utilizing **Ant Design** (`antd`) for professional UI components, **React Router** for navigation, and **Axios** for API calls.
*   **Database:** A relational database (managed via SQLAlchemy) handling models for Students, Teachers, Classrooms, Exams, Seats, and Seating Allocations.

---

### **Core Features**

#### 1. **Student Management**
*   **Bulk Upload:** Administrators can upload student records in bulk via `.xlsx` Excel files. The backend extracts the USN (University Seat Number) and Name, automatically skipping duplicates.
*   **Record Management:** View the list of all students and delete specific student records as needed.

#### 2. **Classroom Configuration**
*   **Dynamic Layouts:** When adding a classroom, you can specify exactly how it is laid out physically:
    *   Room Number
    *   Number of seats per bench (usually 2 or 3)
    *   Number of benches in the Left, Middle, and Right columns.
*   **Auto-Seat Generation:** Based on the configuration, the system automatically calculates the capacity and generates individual `Seat` records for every specific position on every bench in the room.

#### 3. **Exam & Timetable Management**
*   **Timetable Upload:** You can upload an entire exam schedule via Excel. The system uses a parser to figure out the dates, sessions (Morning - `MN`, Afternoon - `AN`), subjects, and the branches associated with each exam.
*   **Manual Entry & Editing:** You can also manually add, update, or delete single exam entries, including assigning an exam to a specific semester, branch, and teacher.

#### 4. **Smart Seating Allocation Algorithm**
*   **Conflict Prevention:** The core feature is the `/api/allocation/generate` route. When triggered for a specific date and session, the algorithm attempts to assign students to seats in a way that minimizes adjacent students writing the same subject.
*   **Two Allocation Modes:**
    *   **Mixed Semesters (`mix_sems` = True):** The system gathers all students writing exams in that session, groups them by subject, and intelligently interleaves them. It places the first student of each subject at the first seat position, the next at the second position, etc., cycling through the subjects to maximize the distance between students taking the same paper.
    *   **Semester-Wise (`mix_sems` = False):** Allocates classrooms block-by-block based on the semester, then groups the students by subject within their specific semester block.
*   **Conflict Tracking:** After generation, the system returns a report detailing how many successful allocations were made and flags any "conflicts" (cases where it had no choice but to seat students taking the same exam on the same bench).

#### 5. **Reporting & Exports**
*   The system can generate final seating charts in both **PDF** and **Excel (.xlsx)** formats (e.g., `seating_chart_2026_06_08_MN.pdf`), making it easy to print and stick on notice boards or classroom doors.

---

### **How it Works (The Workflow)**

1.  **Setup the Infrastructure:** The admin logs into the system and inputs all the physical Classrooms along with their bench layouts.
2.  **Import the Data:** The admin uploads the `.xlsx` files containing the list of enrolled Students and the Exam Timetable.
3.  **Generate Seating:** For a given day (e.g., `2026-06-08 Morning Session`), the admin clicks "Generate Allocation". 
4.  **Backend Processing:** 
    *   The backend retrieves all exams happening in that session.
    *   It pulls the students belonging to those respective branches and semesters.
    *   It lists all available seats across all configured classrooms.
    *   It runs the interleaving algorithm to map students to specific `seat_ids` while minimizing adjacencies for the same subject.
    *   It clears any old allocations for that session and saves the new ones to the database.
5.  **Output:** The admin views the finalized seating chart on the frontend dashboard and can download the exported PDF/Excel files to distribute to invigilators and students.