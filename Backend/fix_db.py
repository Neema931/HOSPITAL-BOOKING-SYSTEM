from app import app
from db import db
from sqlalchemy import text

with app.app_context():
    try:
        db.session.execute('ALTER TABLE appointment ADD COLUMN user_id INTEGER')
        db.session.commit()
        print(" user_id column added successfully!")
    except Exception as e:
        print("", e)