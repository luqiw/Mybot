from sqlalchemy import Column, Integer, String, DateTime
from app.database import Base

class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True)
    token_hash = Column(String, unique=True, index=True)
    telegram_id = Column(String, index=True)
    expires_at = Column(DateTime, nullable=False)
