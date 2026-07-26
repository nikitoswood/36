from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

# ---------------- База данных ----------------

DATABASE_URL = "sqlite:///participants.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# ---------------- Модель ----------------

class Participant(Base):
    __tablename__ = "participants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True)
    event = Column(String)
    age = Column(Integer)

Base.metadata.create_all(bind=engine)

# ---------------- Pydantic ----------------

class ParticipantCreate(BaseModel):
    name: str
    email: EmailStr
    event: str
    age: int

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if any(char.isdigit() for char in value):
            raise ValueError("Name must not contain numbers")
        return value

    @field_validator("age")
    @classmethod
    def check_age(cls, value):
        if value < 12 or value > 120:
            raise ValueError("Age must be between 12 and 120")
        return value

class ParticipantResponse(ParticipantCreate):
    id: int

    class Config:
        from_attributes = True

# ---------------- FastAPI ----------------

app = FastAPI()

@app.post("/participants/", response_model=ParticipantResponse)
def create_participant(participant: ParticipantCreate):

    db = SessionLocal()

    existing = db.query(Participant).filter(
        Participant.email == participant.email
    ).first()

    if existing:
        db.close()
        raise HTTPException(
            status_code=422,
            detail="Email already exists"
        )

    new = Participant(
        name=participant.name,
        email=participant.email,
        event=participant.event,
        age=participant.age
    )

    db.add(new)
    db.commit()
    db.refresh(new)
    db.close()

    return new


@app.get("/participants/", response_model=list[ParticipantResponse])
def get_participants():

    db = SessionLocal()
    participants = db.query(Participant).all()
    db.close()

    return participants