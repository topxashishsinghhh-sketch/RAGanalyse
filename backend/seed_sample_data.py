"""Seed sample data into the PolicyTime database.

This data is clearly labelled as SAMPLE DATA. It is meant for demo and testing
only and can be removed without affecting real data. Run with:

    python seed_sample_data.py
"""
from datetime import datetime, timedelta

from app.core.security import hash_password
from app.db.session import SessionLocal, engine, init_db
from app.models.base import Base
from app.models.college_structure import (
    AdmissionBatch,
    Course,
    ParentChildLink,
    Section,
    Semester,
    Specialization,
    StaffAssignment,
    StudentProfile,
    SubSpecialization,
    Year,
)
from app.models.college_structure import Subject
from app.models.notice import Notice
from app.models.user import User
from sqlalchemy import delete


def clear_all(db):
    """Remove all sample data so the script is safe to re-run."""
    for table in [
        Notice.__table__,
        StaffAssignment.__table__,
        ParentChildLink.__table__,
        StudentProfile.__table__,
        Section.__table__,
        Semester.__table__,
        Year.__table__,
        AdmissionBatch.__table__,
        SubSpecialization.__table__,
        Specialization.__table__,
        Course.__table__,
        User.__table__,
    ]:
        db.execute(delete(table))
    db.commit()


def main():
    db = SessionLocal()
    try:
        # Ensure tables (and the FTS5 index) exist before seeding.
        init_db()
        clear_all(db)
        now = datetime.now()

        # ---------- College users ----------
        admin = User(
            email="admin@college.edu",
            hashed_password=hash_password("Admin123!"),
            full_name="College Admin",
            role="admin",
            is_active=True,
            is_verified=True,
        )
        teacher = User(
            email="teacher@college.edu",
            hashed_password=hash_password("Teacher123!"),
            full_name="Ravi Teacher",
            role="teacher",
            is_active=True,
            is_verified=True,
        )
        student_a = User(
            email="student.a@college.edu",
            hashed_password=hash_password("Student123!"),
            full_name="Arun Student",
            role="student",
            is_active=True,
            is_verified=True,
        )
        student_b = User(
            email="student.b@college.edu",
            hashed_password=hash_password("Student123!"),
            full_name="Bina Student",
            role="student",
            is_active=True,
            is_verified=True,
        )
        parent = User(
            email="parent@college.edu",
            hashed_password=hash_password("Parent123!"),
            full_name="Arun's Parent",
            role="parent",
            is_active=True,
            is_verified=True,
        )
        db.add_all([admin, teacher, student_a, student_b, parent])
        db.commit()

        # ---------- College structure ----------
        btech = Course(name="Bachelor of Technology", code="BTECH")
        bca = Course(name="Bachelor of Computer Applications", code="BCA")
        db.add_all([btech, bca])
        db.commit()

        it_spec = Specialization(course_id=btech.id, name="Information Technology", code="IT")
        bca_gen = Specialization(course_id=bca.id, name="General", code="GEN")
        db.add_all([it_spec, bca_gen])
        db.commit()

        it_gen = SubSpecialization(specialization_id=it_spec.id, name="General", code="GEN")
        bca_gen_sub = SubSpecialization(specialization_id=bca_gen.id, name="General", code="GEN")
        db.add_all([it_gen, bca_gen_sub])
        db.commit()

        batch_2024 = AdmissionBatch(
            sub_specialization_id=it_gen.id, name="2024 Batch", year=2024
        )
        batch_2023 = AdmissionBatch(
            sub_specialization_id=bca_gen_sub.id, name="2023 Batch", year=2023
        )
        db.add_all([batch_2024, batch_2023])
        db.commit()

        year_1 = Year(admission_batch_id=batch_2024.id, name="1st Year")
        year_2 = Year(admission_batch_id=batch_2023.id, name="2nd Year")
        db.add_all([year_1, year_2])
        db.commit()

        sem_1 = Semester(year_id=year_1.id, name="Semester 1")
        sem_2 = Semester(year_id=year_2.id, name="Semester 1")
        db.add_all([sem_1, sem_2])
        db.commit()

        section_a = Section(semester_id=sem_1.id, name="Section A")
        section_b = Section(semester_id=sem_1.id, name="Section B")
        db.add_all([section_a, section_b])
        db.commit()

        # ---------- Student profiles (approved by admin) ----------
        db.add(
            StudentProfile(
                user_id=student_a.id,
                course_id=btech.id,
                specialization_id=it_spec.id,
                sub_specialization_id=it_gen.id,
                admission_batch_id=batch_2024.id,
                year_id=year_1.id,
                semester_id=sem_1.id,
                section_id=section_a.id,
                is_approved=True,
            )
        )
        db.add(
            StudentProfile(
                user_id=student_b.id,
                course_id=btech.id,
                specialization_id=it_spec.id,
                sub_specialization_id=it_gen.id,
                admission_batch_id=batch_2024.id,
                year_id=year_1.id,
                semester_id=sem_1.id,
                section_id=section_b.id,
                is_approved=True,
            )
        )
        db.commit()

        # ---------- Parent linked to child (approved by admin) ----------
        db.add(
            ParentChildLink(
                parent_user_id=parent.id,
                student_user_id=student_a.id,
                is_approved=True,
            )
        )
        db.commit()

        # ---------- Teacher assigned to Section A ----------
        db.add(
            StaffAssignment(
                staff_user_id=teacher.id,
                course_id=btech.id,
                specialization_id=it_spec.id,
                section_id=section_a.id,
                is_active=True,
            )
        )
        db.commit()

        # ---------- Sample notices ----------
        # Notice for Section A only -> must NOT reach Section B
        db.add(
            Notice(
                title="Section A Mid-term Exam Schedule",
                type="exam",
                content="Mid-term exams for Section A start on 5th August 2026.",
                audience="students",
                target_level="section",
                target_id=section_a.id,
                start_at=now,
                end_at=now + timedelta(days=30),
                status="active",
                created_by=teacher.id,
            )
        )
        # Notice for Section B only -> must NOT reach Section A
        db.add(
            Notice(
                title="Section B Library Workshop",
                type="update",
                content="Library workshop for Section B on 10th August 2026.",
                audience="students",
                target_level="section",
                target_id=section_b.id,
                start_at=now,
                end_at=now + timedelta(days=30),
                status="active",
                created_by=teacher.id,
            )
        )
        # Notice for all students
        db.add(
            Notice(
                title="College Holiday - Independence Day",
                type="circular",
                content="College closed on 15th August 2026 for Independence Day.",
                audience="students",
                target_level="college",
                target_id=None,
                start_at=now,
                end_at=now + timedelta(days=40),
                status="active",
                created_by=admin.id,
            )
        )
        # Notice shared with parents
        db.add(
            Notice(
                title="Parent-Teacher Meeting",
                type="update",
                content="PTM scheduled for all parents on 20th August 2026.",
                audience="parents",
                target_level="college",
                target_id=None,
                start_at=now,
                end_at=now + timedelta(days=40),
                status="active",
                created_by=admin.id,
            )
        )
        db.commit()

        print("Sample data seeded successfully.")
        print("Login credentials (sample data):")
        print("  admin@college.edu / Admin123!  (admin)")
        print("  teacher@college.edu / Teacher123!  (teacher)")
        print("  student.a@college.edu / Student123!  (student, Section A)")
        print("  student.b@college.edu / Student123!  (student, Section B)")
        print("  parent@college.edu / Parent123!  (parent of student.a)")
    finally:
        db.close()


if __name__ == "__main__":
    main()
