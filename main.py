"""FocusMate FastAPI application.

이 파일은 다음을 모두 포함합니다:
- FastAPI 앱 및 라우터
- SQLAlchemy 모델/DB 설정
- Pydantic 요청/응답 스키마
- 핵심 API 비즈니스 로직
"""

from typing import Generator, List

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Boolean, Integer, String, create_engine
from sqlalchemy.orm import Mapped, Session, declarative_base, mapped_column, sessionmaker

from fastapi.middleware.cors import CORSMiddleware




# SQLite 데이터베이스 URL (기본값: 프로젝트 루트의 focusmate.db)
DATABASE_URL = "sqlite:///./focusmate.db"

# SQLite 사용 시 멀티스레드 접근을 위해 check_same_thread=False 필요
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# SQLAlchemy 세션 팩토리
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# SQLAlchemy 모델 베이스
Base = declarative_base()


class Task(Base):
    """Task 데이터베이스 모델."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    focus_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


# 애플리케이션 시작 시 테이블 자동 생성
Base.metadata.create_all(bind=engine)


class TaskCreate(BaseModel):
    """할 일 생성 요청 스키마."""

    title: str


class TaskResponse(BaseModel):
    """할 일 응답 스키마."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    focus_count: int
    completed: bool


def get_db() -> Generator[Session, None, None]:
    """요청 단위 DB 세션 의존성."""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 1. FastAPI 객체 생성
app = FastAPI(title="FocusMate API", version="1.0.0")

# 2. CORS 설정 추가 (반드시 FastAPI 객체 생성 직후에 와야 합니다)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/tasks", response_model=List[TaskResponse])
def get_tasks(db: Session = Depends(get_db)) -> List[Task]:
    """전체 할 일 목록 조회."""

    return db.query(Task).all()


@app.post("/api/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> Task:
    """새로운 할 일 추가."""

    task = Task(title=payload.title)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.patch("/api/tasks/{task_id}/focus", response_model=TaskResponse)
def increase_focus_count(task_id: int, db: Session = Depends(get_db)) -> Task:
    """특정 할 일의 집중 세션 카운트 1 증가.

    - task_id가 존재하면 focus_count를 +1 후 반환
    - 존재하지 않으면 404 에러 반환
    """

    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    task.focus_count += 1
    db.commit()
    db.refresh(task)
    return task


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> None:
    """특정 할 일 삭제.

    - task_id가 존재하면 삭제 후 204 반환
    - 존재하지 않으면 404 에러 반환
    """

    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    db.delete(task)
    db.commit()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
