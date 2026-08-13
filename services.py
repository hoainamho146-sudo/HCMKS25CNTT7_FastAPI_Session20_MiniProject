from sqlalchemy.orm import Session

from models import Student, Classroom


def check_classroom(db: Session, class_id: int):
    classroom = db.query(Classroom).filter(
        Classroom.id == class_id
    ).first()

    if not classroom:
        return None, "Classroom not found"

    if classroom.status != "active":
        return None, "Classroom is not active"

    student_count = db.query(Student).filter(
        Student.class_id == class_id
    ).count()

    if student_count >= classroom.max_students:
        return None, "Classroom is full"

    return classroom, None