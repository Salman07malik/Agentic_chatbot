# database/models.py
"""
SQLAlchemy ORM models for the Bling Recruitment Chatbot.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()


class UserDB(Base):
    """
    User session model.
    Tracks user progress through the recruitment chatbot flow.
    """
    __tablename__ = "users"
    
    user_id = Column(String(36), primary_key=True)
    phase = Column(String(20), default='qa')  # qa -> data_collection -> complete
    full_name = Column(String(255), nullable=True)
    age = Column(String(10), nullable=True)
    phone_number = Column(String(15), nullable=True)
    postal_code = Column(String(10), nullable=True)
    current_field = Column(String(50), nullable=True)  # Current field being collected
    data_collection_complete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    last_active = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class ConversationHistoryDB(Base):
    """
    Conversation history model.
    Stores all messages exchanged between user and bot.
    """
    __tablename__ = "conversation_history"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now, index=True)

