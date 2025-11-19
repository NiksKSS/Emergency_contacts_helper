from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from models import Base
from datetime import datetime

DB_PATH = os.path.join('data', 'emergency.db')
engine = create_engine(f'sqlite:///{DB_PATH}', echo=False, future=True)

SessionLocal = sessionmaker(bind=engine, future=True, expire_on_commit=False)

def log_action(session=None, username=None, user_id=None, action=None, ip=None, details=None):
    """
    Записывает событие в таблицу audit.
    Если session не передана — откроет собственную сессию и сам её закроет.
    Это безопаснее: не пытаемся использовать объекты из другой (закрытой) сессии.
    """
    from models import AuditLog
    close_after = False
    try:
        if session is None:
            session = SessionLocal()
            close_after = True
        entry = AuditLog(username=username, user_id=user_id, action=action, ip=ip, details=details)
        session.add(entry)
        session.commit()
    except Exception:
        try:
            session.rollback()
        except Exception:
            pass
    finally:
        if close_after:
            session.close()
