# database/manager.py
"""
Database manager for handling all database operations.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
from typing import Optional, List

from database.models import Base, UserDB, ConversationHistoryDB


class DatabaseManager:
    """
    Manages database connections and CRUD operations for users and conversations.
    """
    
    def __init__(self, database_url: str):
        """
        Initialize database connection and create tables.
        
        Args:
            database_url: SQLAlchemy database connection string
        """
        self.engine = create_engine(database_url, echo=False)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
    
    def get_db(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    # =========================================================================
    # USER OPERATIONS
    # =========================================================================
    
    def create_user(self, user_id: str) -> dict:
        """Create a new user session."""
        db = self.get_db()
        try:
            user = UserDB(
                user_id=user_id,
                phase='qa',
                current_field=None,
                data_collection_complete=False,
                created_at=datetime.now(),
                last_active=datetime.now()
            )
            db.add(user)
            db.commit()
            return self._user_to_dict(user)
        finally:
            db.close()
    
    def get_user(self, user_id: str) -> Optional[dict]:
        """Get user by ID and update last_active timestamp."""
        db = self.get_db()
        try:
            user = db.query(UserDB).filter(UserDB.user_id == user_id).first()
            if user:
                user.last_active = datetime.now()
                db.commit()
                return self._user_to_dict(user)
            return None
        finally:
            db.close()
    
    def update_user(self, user_id: str, **kwargs) -> dict:
        """Update user fields."""
        db = self.get_db()
        try:
            user = db.query(UserDB).filter(UserDB.user_id == user_id).first()
            if not user:
                raise ValueError(f"User {user_id} not found")
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            user.last_active = datetime.now()
            db.commit()
            return self._user_to_dict(user)
        finally:
            db.close()

    def get_all_users(self) -> List[dict]:
        """Get all users (for admin/debug purposes)."""
        db = self.get_db()
        try:
            users = db.query(UserDB).all()
            return [self._user_to_dict(user) for user in users]
        finally:
            db.close()
    
    # =========================================================================
    # CONVERSATION HISTORY OPERATIONS
    # =========================================================================
    
    def add_message(self, user_id: str, role: str, content: str) -> None:
        """Add a single message to conversation history."""
        db = self.get_db()
        try:
            msg = ConversationHistoryDB(
                user_id=user_id, 
                role=role, 
                content=content
            )
            db.add(msg)
            db.commit()
        finally:
            db.close()

    def get_conversation_history(self, user_id: str, limit: int = 20) -> List[dict]:
        """
        Get conversation history for a user.
        Returns messages in chronological order (oldest first).
        """
        db = self.get_db()
        try:
            conversations = db.query(ConversationHistoryDB)\
                .filter(ConversationHistoryDB.user_id == user_id)\
                .order_by(ConversationHistoryDB.timestamp.desc())\
                .limit(limit).all()
            
            # Return in chronological order (oldest first)
            return [
                {'role': c.role, 'content': c.content} 
                for c in reversed(conversations)
            ]
        finally:
            db.close()
    
    # =========================================================================
    # HELPERS
    # =========================================================================
    
    def _user_to_dict(self, user: UserDB) -> dict:
        """Convert UserDB model to dictionary."""
        return {
            'user_id': user.user_id,
            'phase': user.phase,
            'full_name': user.full_name,
            'age': user.age,
            'phone_number': user.phone_number,
            'postal_code': user.postal_code,
            'current_field': user.current_field,
            'data_collection_complete': user.data_collection_complete,
            'created_at': user.created_at.isoformat(),
            'last_active': user.last_active.isoformat()
        }

