from .database import Base
from sqlalchemy import Column,Integer,String,Boolean,ForeignKey,DateTime,UniqueConstraint,Text,CheckConstraint
from sqlalchemy.sql.expression import text
from sqlalchemy.sql.sqltypes import TIMESTAMP,Boolean,DateTime
from enum import Enum
from datetime import datetime

class UserRole(str,Enum):
    ADMIN="admin"
    ORGANIZER="organizer"
    ATTENDEE="attendee"


class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True,nullable=False)
    name=Column(String,nullable=False)
    email=Column(String,nullable=False,unique=True)
    password=Column(String,nullable=False)
    role=Column(String,nullable=False,server_default='attendee')
    created_at=Column(TIMESTAMP(timezone=True),nullable=False,server_default=text('now()'))
    is_verified = Column(Boolean, default=False, nullable=False)

class Event(Base):
    __tablename__="events"
    id=Column(Integer,primary_key=True,nullable=False)
    title=Column(String,nullable=False)
    description=Column(String,nullable=False)
    date=Column(DateTime,nullable=False)
    location=Column(String,nullable=False)
    capacity=Column(Integer,nullable=False)
    organizer_id=Column(Integer,ForeignKey("users.id",ondelete="CASCADE"),nullable=False)
    category_id=Column(Integer,ForeignKey("categories.id",ondelete="RESTRICT"),nullable=False)
    status=Column(String,nullable=False,server_default="upcoming")

class Registration(Base):
    __tablename__="registrations" 
    __table_args__=(
        UniqueConstraint("user_id","event_id",name="unique_user_event"), #user_id, event_id: The two columns whose combination must be unique.name: The identifier given to this database constraint.__table_args__: Used to define additional table-level rules.
    )
    id = Column(Integer, primary_key=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    status = Column(String, nullable=False, server_default="registered")
    is_checked_in = Column(Boolean, default=False, nullable=False)
    checked_in_at = Column(DateTime, nullable=True)

class Category(Base):
    __tablename__="categories"
    id=Column(Integer,primary_key=True,nullable=False)
    name=Column(String,nullable=False,unique=True)
    description=Column(String,nullable=True)


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("user_id", "event_id", name="unique_user_event_review"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="check_review_rating"),
    )


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    token_hash = Column(String, unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)