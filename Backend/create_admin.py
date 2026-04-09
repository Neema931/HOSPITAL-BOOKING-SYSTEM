# create_admin.py
from flask import Flask
from werkzeug.security import generate_password_hash
from db import db  # Only import the db instance here
from models import User  # Import User from models.py
import os

# Ensure instance folder exists
if not os.path.exists("instance"):
    os.makedirs("instance")

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///instance/sickle_care.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    # Create all tables if they don't exist
    db.create_all()
    print("All tables created successfully!")

    # Check if admin user already exists
    admin = User.query.filter_by(name="Neema").first()
    if not admin:
        new_admin = User(
            name="Neema",  # must match the column in User model
            email="neemaisabel@gmail.com",
            password=generate_password_hash("sisi"),  # hashed password
            role="admin"   # make sure User model has 'role'
        )
        db.session.add(new_admin)
        db.session.commit()
        print("Admin user created successfully!")
    else:
        print("Admin user already exists.")