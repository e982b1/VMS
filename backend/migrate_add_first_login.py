"""
Migration: Add first_login column to users table
Run this after deploying the new code.
"""
from app.database import engine, SessionLocal, Base
from app.models.user import User
from sqlalchemy import text


def migrate():
    db = SessionLocal()
    try:
        # Check if column already exists
        result = db.execute(text(
            "SHOW COLUMNS FROM users LIKE 'first_login'"
        )).fetchone()

        if not result:
            # Add the column with default True for existing users
            db.execute(text(
                "ALTER TABLE users ADD COLUMN first_login BOOLEAN DEFAULT TRUE"
            ))
            db.commit()
            print("Added first_login column to users table")
        else:
            print("first_login column already exists")

        # Set existing users' first_login to False (they've already logged in)
        db.execute(text(
            "UPDATE users SET first_login = FALSE WHERE first_login IS NULL"
        ))
        db.commit()
        print("Updated existing users' first_login to FALSE")

    except Exception as e:
        db.rollback()
        print(f"Migration failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
