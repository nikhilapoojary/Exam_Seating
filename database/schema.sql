-- ============================================
-- exam_seating database schema
-- ============================================
CREATE DATABASE IF NOT EXISTS exam_seating;
USE exam_seating;
-- --------------------------------------------
-- Table: teacher
-- --------------------------------------------
CREATE TABLE teacher (
    teacher_id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    PRIMARY KEY (teacher_id),
    UNIQUE KEY uq_teacher_email (email)
);
-- --------------------------------------------
-- Table: classroom
-- --------------------------------------------
CREATE TABLE classroom (
    room_id INT NOT NULL AUTO_INCREMENT,
    room_number VARCHAR(10) NOT NULL,
    left_benches INT DEFAULT 6,
    middle_benches INT DEFAULT 6,
    right_benches INT DEFAULT 6,
    seats_per_bench INT DEFAULT 2,
    PRIMARY KEY (room_id),
    UNIQUE KEY uq_room_number (room_number)
);
-- --------------------------------------------
-- Table: seat
-- --------------------------------------------
CREATE TABLE seat (
    seat_id INT NOT NULL AUTO_INCREMENT,
    room_id INT,
    bench_number INT NOT NULL,
    seat_position INT,
    PRIMARY KEY (seat_id),
    KEY fk_seat_room (room_id),
    CONSTRAINT fk_seat_room FOREIGN KEY (room_id) REFERENCES classroom (room_id)
);
-- --------------------------------------------
-- Table: student
-- --------------------------------------------
CREATE TABLE student (
    usn VARCHAR(20) NOT NULL,
    name VARCHAR(100) NOT NULL,
    sem INT,
    branch VARCHAR(50),
    PRIMARY KEY (usn)
);
-- --------------------------------------------
-- Table: exam
-- --------------------------------------------
CREATE TABLE exam (
    id INT NOT NULL AUTO_INCREMENT,
    subject VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    sem INT,
    branch VARCHAR(50),
    teacher_id INT,
    session ENUM('FN', 'AN') DEFAULT 'FN',
    PRIMARY KEY (id),
    KEY fk_exam_teacher (teacher_id),
    CONSTRAINT fk_exam_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (teacher_id)
);
-- --------------------------------------------
-- Table: seating_allocation
-- --------------------------------------------
CREATE TABLE seating_allocation (
    allocation_id INT NOT NULL AUTO_INCREMENT,
    usn VARCHAR(20),
    seat_id INT,
    exam_id INT,
    PRIMARY KEY (allocation_id),
    KEY fk_alloc_student (usn),
    KEY fk_alloc_seat (seat_id),
    KEY fk_alloc_exam (exam_id),
    CONSTRAINT fk_alloc_student FOREIGN KEY (usn) REFERENCES student (usn),
    CONSTRAINT fk_alloc_seat FOREIGN KEY (seat_id) REFERENCES seat (seat_id),
    CONSTRAINT fk_alloc_exam FOREIGN KEY (exam_id) REFERENCES exam (id)
);
-- --------------------------------------------
-- Table: invigilation_duty
-- --------------------------------------------
CREATE TABLE invigilation_duty (
    id INT NOT NULL AUTO_INCREMENT,
    teacher_id INT,
    room_id INT,
    session_key VARCHAR(50),
    PRIMARY KEY (id),
    KEY fk_invig_teacher (teacher_id),
    KEY fk_invig_room (room_id),
    CONSTRAINT fk_invig_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (teacher_id),
    CONSTRAINT fk_invig_room FOREIGN KEY (room_id) REFERENCES classroom (room_id)
);