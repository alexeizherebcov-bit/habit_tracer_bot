# postgres через sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

# если DATABASE_URL=None, упадёт при старте - так и надо, значит забыли .env
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def create_database_session():
    # для Depends в FastAPI
    database_session = SessionLocal()
    try:
        yield database_session
    finally:
        database_session.close()
