import sys
sys.path.insert(0, '.')

from app.database import engine, Base, SessionLocal
from app.models import User, UserRole
from app.utils.security import get_password_hash


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        existing_admin = db.query(User).filter(User.username == 'admin').first()
        if not existing_admin:
            admin = User(
                username='admin',
                email='admin@example.com',
                password=get_password_hash('Admin123*'),
                role=UserRole.ADMIN.value,
                department='IT'
            )
            db.add(admin)

        existing_security = db.query(User).filter(User.username == 'security').first()
        if not existing_security:
            security = User(
                username='security',
                email='security@example.com',
                password=get_password_hash('Security123*'),
                role=UserRole.SECURITY.value,
                department='安全部'
            )
            db.add(security)

        existing_developer = db.query(User).filter(User.username == 'developer').first()
        if not existing_developer:
            developer = User(
                username='developer',
                email='developer@example.com',
                password=get_password_hash('Developer123*'),
                role=UserRole.DEVELOPER.value,
                department='研发部'
            )
            db.add(developer)

        db.commit()
        print('Database initialized successfully!')
        print('Default users:')
        print('  admin / Admin123*')
        print('  security / Security123*')
        print('  developer / Developer123*')

    except Exception as e:
        print(f'Error: {e}')
        db.rollback()
    finally:
        db.close()


if __name__ == '__main__':
    init_db()
