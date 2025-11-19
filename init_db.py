# init_db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, User, EmergencyContact
from werkzeug.security import generate_password_hash
import os

DB_DIR = 'data'
DB_PATH = os.path.join(DB_DIR, 'emergency.db')
os.makedirs(DB_DIR, exist_ok=True)

engine = create_engine(f'sqlite:///{DB_PATH}', echo=False, future=True)

Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine, future=True)
session = Session()

if session.query(EmergencyContact).count() == 0:
    demo = [
        EmergencyContact(name='Пожарная служба города', type='fire', region='Центр', phone='+7 495 111-11-11', work_hours='круглосуточно', note='Тестовая запись'),
        EmergencyContact(name='Скорая помощь района', type='medical', region='Южный', phone='+7 495 222-22-22', work_hours='круглосуточно'),
    ]
    session.add_all(demo)
    session.commit()
    print("Добавлены демонстрационные контакты")

if not session.query(User).filter_by(username='admin').first():
    admin = User(username='admin', password_hash=generate_password_hash('admin123'), role='admin')
    session.add(admin)
    session.commit()
    print("Создан пользователь admin с паролем admin123")
else:
    print("Пользователь admin уже существует")

session.close()
print(f"БД готова: {DB_PATH}")
