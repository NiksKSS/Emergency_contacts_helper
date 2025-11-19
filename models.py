from datetime import datetime, timedelta
from sqlalchemy import (Column, Integer, String, DateTime, Boolean, Text, ForeignKey)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), default='user')
    failed_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)

    # new fields
    full_name = Column(String(200), nullable=True)
    position = Column(String(200), nullable=True)
    comment = Column(Text, nullable=True)
    identifier = Column(String(120), nullable=True)
    can_edit = Column(Boolean, default=False)


class EmergencyContact(Base):
    __tablename__ = 'contacts'
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)        # Название службы — обяз.
    type = Column(String(50), nullable=False)         # тип (пожарная/медицинская/полиция...)
    region = Column(String(100), nullable=False)      # регион — обяз.
    phone = Column(String(50), nullable=False)        # телефон — обяз. (валидация в форме)
    work_hours = Column(String(200), nullable=True)   # время работы
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    archived = Column(Boolean, default=False)

    # статус требует проверки, если updated_at >30 дней назад
    def requires_check(self):
        return (datetime.utcnow() - self.updated_at) > timedelta(days=30)

class AuditLog(Base):
    __tablename__ = 'audit'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    username = Column(String(64), nullable=True)
    action = Column(String(200))
    timestamp = Column(DateTime, default=datetime.utcnow)
    ip = Column(String(64), nullable=True)
    details = Column(Text, nullable=True)

    user = relationship("User", backref="audit_logs")

class Responder(Base):
    __tablename__ = 'responders'
    id = Column(Integer, primary_key=True)
    fullname = Column(String(200), nullable=False)
    organization = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=False)
    email = Column(String(120), nullable=True)
    region = Column(String(100), nullable=True)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='pending')  # pending / approved / rejected
    handled_by = Column(Integer, ForeignKey('users.id'), nullable=True)  # админ, который обработал
    handled_at = Column(DateTime, nullable=True)