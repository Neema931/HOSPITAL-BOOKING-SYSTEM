from db import db
from models import User, Doctor, Hospital, SystemSettings
from werkzeug.security import generate_password_hash
from flask import Flask
import os

# Get absolute path
basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

# FIXED DATABASE PATH
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'sickle_care.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Ensure instance folder exists
os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)

with app.app_context():
    db.create_all()
    print("All tables created successfully!")

    admin = User.query.filter_by(name="Neema").first()

    if not admin:
        new_admin = User(
            name="Neema",
            email="neemaisabel@gmail.com",
            password=generate_password_hash("sisi"),
            role="admin"
        )
        db.session.add(new_admin)
        db.session.commit()
        print("Admin user created successfully!")
    else:
        print("Admin user already exists.")

    # Create default hospital if not exists
    hospital = Hospital.query.filter_by(location="Kenyatta Avenue, opposite Westside Mall").first()
    if not hospital:
        hospital = Hospital(
            name="Nakuru Hematology Center",
            address="Kenyatta Avenue, opposite Westside Mall",
            phone="+254712345678",
            city="Nakuru",
            state="Nakuru",
            location="Kenyatta Avenue, opposite Westside Mall",
            service="Hematology Support",
            notes="Private hospital",
            doctor="Dr. Janice Njeri"
        )
        db.session.add(hospital)
        db.session.commit()
        print("Default hospital created!")

    # Create default doctor
    doctor = Doctor.query.filter_by(email="janicenjeri@gmail.com").first()
    if not doctor:
        new_doctor = Doctor(
            email="janicenjeri@gmail.com",
            password=generate_password_hash("password123"),  # Default password
            first_name="Janice",
            last_name="Njeri",
            specialization="Hematology",
            license_number="LIC123456",
            phone="+254712345678",
            hospital_id=hospital.id
        )
        db.session.add(new_doctor)
        db.session.commit()
        print("Default doctor created: janicenjeri@gmail.com with password 'password123'")
    else:
        print("Default doctor already exists.")