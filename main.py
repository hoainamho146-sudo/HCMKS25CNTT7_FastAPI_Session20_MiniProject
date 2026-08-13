from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from database import Base, engine, get_db
from models import Student, Classroom
from schemas import (
    StudentCreate,
    StudentUpdate,
    StudentResponse,
    APIResponse
)
from services import check_classroom


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Student Management API",
    version="1.0.0"
)


def response_data(status_code, message, data, error, path):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now(timezone.utc),
        "path": path
    }


@app.get("/students")
def get_students(
    name: str | None = None,
    student_code: str | None = None,
    email: str | None = None,
    class_id: int | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Student).options(
        joinedload(Student.classroom)
    )

    if name:
        query = query.filter(
            Student.full_name.ilike(f"%{name}%")
        )

    if student_code:
        query = query.filter(
            Student.student_code.ilike(f"%{student_code}%")
        )

    if email:
        query = query.filter(
            Student.email.ilike(f"%{email}%")
        )

    if class_id:
        query = query.filter(
            Student.class_id == class_id
        )

    students = query.all()

    return response_data(
        200,
        "Get students successfully",
        students,
        None,
        "/students"
    )


@app.get("/students/{student_id}")
def get_student(
    student_id: int,
    db: Session = Depends(get_db)
):
    student = db.query(Student).options(
        joinedload(Student.classroom)
    ).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return response_data(
        200,
        "Get student successfully",
        student,
        None,
        f"/students/{student_id}"
    )


@app.post(
    "/students",
    status_code=201
)
def create_student(
    student_data: StudentCreate,
    db: Session = Depends(get_db)
):
    if student_data.gender not in [
        "male",
        "female",
        "other"
    ]:
        raise HTTPException(
            status_code=422,
            detail="Gender must be male, female or other"
        )

    existing_code = db.query(Student).filter(
        Student.student_code == student_data.student_code
    ).first()

    if existing_code:
        raise HTTPException(
            status_code=409,
            detail="Student code already exists"
        )

    existing_email = db.query(Student).filter(
        Student.email == student_data.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email already exists"
        )

    classroom, error = check_classroom(
        db,
        student_data.class_id
    )

    if error:
        raise HTTPException(
            status_code=400,
            detail=error
        )

    student = Student(
        student_code=student_data.student_code,
        full_name=student_data.full_name,
        email=student_data.email,
        age=student_data.age,
        gender=student_data.gender,
        class_id=student_data.class_id
    )

    db.add(student)
    db.commit()
    db.refresh(student)

    student = db.query(Student).options(
        joinedload(Student.classroom)
    ).filter(
        Student.id == student.id
    ).first()

    return response_data(
        201,
        "Student created successfully",
        student,
        None,
        "/students"
    )


@app.put("/students/{student_id}")
def update_student(
    student_id: int,
    student_data: StudentUpdate,
    db: Session = Depends(get_db)
):
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    data = student_data.model_dump(
        exclude_unset=True
    )

    if "gender" in data:
        if data["gender"] not in [
            "male",
            "female",
            "other"
        ]:
            raise HTTPException(
                status_code=422,
                detail="Gender must be male, female or other"
            )

    if "student_code" in data:
        existing_code = db.query(Student).filter(
            Student.student_code == data["student_code"],
            Student.id != student_id
        ).first()

        if existing_code:
            raise HTTPException(
                status_code=409,
                detail="Student code already exists"
            )

    if "email" in data:
        existing_email = db.query(Student).filter(
            Student.email == data["email"],
            Student.id != student_id
        ).first()

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="Email already exists"
            )

    if "class_id" in data:
        if data["class_id"] != student.class_id:
            classroom, error = check_classroom(
                db,
                data["class_id"]
            )

            if error:
                raise HTTPException(
                    status_code=400,
                    detail=error
                )

    for key, value in data.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)

    student = db.query(Student).options(
        joinedload(Student.classroom)
    ).filter(
        Student.id == student_id
    ).first()

    return response_data(
        200,
        "Student updated successfully",
        student,
        None,
        f"/students/{student_id}"
    )