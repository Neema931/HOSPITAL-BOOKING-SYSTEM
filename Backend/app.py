# app.py for Sickle Care Connect
import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash, session
from flask_cors import CORS
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from db import db
from routes import routes
from doctor_routes import doctor_routes
from models import User, Appointment, Medication, Symptom, MedicalProfile, Report, SystemAlert, DoctorAppointment, Hospital, Prescription, Doctor, DoctorPatient, ConsultationNote
from utils import get_user_by_username

# ------------------------------
# Create Flask app
# ------------------------------
app = Flask(__name__)
app.secret_key = "supersecretkey"

CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

# ------------------------------
# Database Configuration
# ------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_FOLDER = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_FOLDER, exist_ok=True)

DB_PATH = os.path.join(INSTANCE_FOLDER, "sickle_care.db")
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
print("Using database at:", DB_PATH)

db.init_app(app)

# ------------------------------
# Register Blueprints
# ------------------------------
app.register_blueprint(routes)
app.register_blueprint(doctor_routes)

# ------------------------------
# Error Handler
# ------------------------------
@app.errorhandler(500)
def internal_error(error):
    response = jsonify({'message': 'Internal server error', 'error': str(error)})
    response.status_code = 500
    return response

# ------------------------------
# Database Migration + Cleanup
# ------------------------------
with app.app_context():
    try:
        inspector = inspect(db.engine)
        appointment_cols = [c['name'] for c in inspector.get_columns('appointment')]

        if 'notes' not in appointment_cols:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN notes TEXT'))

        if 'status' not in appointment_cols:
            db.session.execute(
                text("ALTER TABLE appointment ADD COLUMN status VARCHAR(50) DEFAULT 'pending'")
            )

        # Migration for hospital table
        hospital_cols = [c['name'] for c in inspector.get_columns('hospital')]
        if 'location' not in hospital_cols:
            db.session.execute(text("ALTER TABLE hospital ADD COLUMN location TEXT"))
        if 'service' not in hospital_cols:
            db.session.execute(text("ALTER TABLE hospital ADD COLUMN service VARCHAR(200) DEFAULT ''"))
        if 'notes' not in hospital_cols:
            db.session.execute(text("ALTER TABLE hospital ADD COLUMN notes TEXT"))
        if 'doctor' not in hospital_cols:
            db.session.execute(text("ALTER TABLE hospital ADD COLUMN doctor VARCHAR(150) DEFAULT ''"))

        # Migration for user table
        user_cols = [c['name'] for c in inspector.get_columns('user')]
        if 'status' not in user_cols:
            db.session.execute(text("ALTER TABLE user ADD COLUMN status VARCHAR(20) DEFAULT 'active'"))

        db.session.commit()
        print("Database migration completed successfully!")

    except Exception as e:
        print("Migration skipped:", e)

    # Clean up past cancelled appointments
    try:
        today_str = datetime.now().date().isoformat()
        Appointment.query.filter(
            Appointment.status == 'cancelled',
            Appointment.preferred_date < today_str
        ).delete()
        DoctorAppointment.query.filter(
            DoctorAppointment.status == 'cancelled',
            DoctorAppointment.appointment_date < datetime.now()
        ).delete()
        db.session.commit()
    except Exception as e:
        print("Cleanup skipped:", e)

# ------------------------------
# Home Route
# ------------------------------
@app.route("/")
def home():
    return {"message": "Welcome to Sickle Care Connect API"}

# ------------------------------
# Admin Login
# ------------------------------
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        name = request.form["name"]
        password = request.form["password"]

        user = User.query.filter_by(name=name).first()

        if user:
            if user.role != "admin":
                flash("Access denied: You are not an admin.", "error")
                return redirect(url_for("admin_login"))

            if user.password == password:
                session["admin_user"] = user.name
                flash("Login successful!", "success")
                return redirect(url_for("admin_dashboard"))
            else:
                flash("Incorrect password.", "error")
        else:
            flash("Username not found.", "error")

    return render_template("admin-login.html")

# ------------------------------
# Admin Dashboard
# ------------------------------
@app.route("/admin-dashboard")
def admin_dashboard():
    if "admin_user" not in session:
        flash("Please login first.", "error")
        return redirect(url_for("admin_login"))

    total_patients = User.query.filter_by(role="patient").count()
    total_doctors = Doctor.query.count()

    # Count upcoming appointments
    from datetime import datetime
    today_str = datetime.now().date().isoformat()
    upcoming_appointments = Appointment.query.filter(
        Appointment.preferred_date >= today_str,
        Appointment.status == "pending"  # or "upcoming" depending on your status
    ).count()

    pending_appointments = Appointment.query.filter_by(status="pending").count()

    return render_template(
        "admin-dashboard.html",
        total_patients=total_patients,
        total_doctors=total_doctors,
        upcoming_appointments=upcoming_appointments,
        pending_appointments=pending_appointments,
        page='dashboard'
    )

@app.route("/api/admin/stats", methods=["GET"])
def admin_stats():
    total_patients = User.query.filter_by(role="patient").count()
    total_doctors = Doctor.query.count()

    from datetime import datetime
    today_str = datetime.now().date().isoformat()
    upcoming_appointments = Appointment.query.filter(
        Appointment.preferred_date >= today_str,
        Appointment.status != 'cancelled'
    ).count()
    pending_appointments = Appointment.query.filter_by(status="pending").count()

    return jsonify({
        "total_patients": total_patients,
        "total_doctors": total_doctors,
        "upcoming_appointments": upcoming_appointments,
        "pending_appointments": pending_appointments
    })

# ------------------------------
# System Settings
# ------------------------------
@app.route("/api/settings", methods=["GET"])
def get_settings():
    from models import SystemSettings
    settings = {}
    for setting in SystemSettings.query.all():
        settings[setting.key] = json.loads(setting.value)
    return jsonify(settings)

@app.route("/api/settings", methods=["POST"])
def save_settings():
    from models import SystemSettings
    data = request.get_json()
    for key, value in data.items():
        setting = SystemSettings.query.filter_by(key=key).first()
        if setting:
            setting.value = json.dumps(value)
        else:
            setting = SystemSettings(key=key, value=json.dumps(value))
            db.session.add(setting)
    db.session.commit()
    return jsonify({"message": "Settings saved successfully"})

# ------------------------------
# Logout
# ------------------------------
@app.route("/logout")
def logout():
    session.pop("admin_user", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("admin_login"))





@app.route("/api/appointments/patient", methods=["GET"])
def get_patient_appointments():
    patient_appointments = Appointment.query.all()
    result = []
    for a in patient_appointments:
        result.append({
            "id": a.id,
            "type": "patient",
            "patient_name": a.full_name,   
            "doctor_name": a.doctor,     
            "date": a.preferred_date,
            "status": a.status
        })
    return jsonify(result)



@app.route("/api/appointments/doctor", methods=["GET"])
def get_doctor_appointments():
    doctor_appointments = DoctorAppointment.query.all()
    result = []
    for a in doctor_appointments:
        result.append({
            "id": a.id,
            "type": "doctor",
            "doctor_name": a.doctor.first_name + " " + a.doctor.last_name if a.doctor else "Unknown",
            "patient_name": a.patient.name if a.patient else "Unknown",
            "date": a.appointment_date,
            "status": a.status
        })
    return jsonify(result)





@app.route("/api/appointments", methods=["GET"])
def get_appointments():
    appointments = Appointment.query.all()
    return jsonify([
        {
            "id": a.id,
            "user_id": a.user_id,
            "full_name": a.full_name,
            "phone": a.phone,
            "email": a.email,
            "hospital": a.hospital,
            "doctor": a.doctor,
            "doctor_id": a.doctor_id,
            "preferred_date": a.preferred_date,
            "preferred_time": a.preferred_time,
            "status": a.status
        }
        for a in appointments
    ])


# app.py
@app.route("/appointments.html")
def appointments_page():
    return render_template("appointments.html", page="appointments")

# ------------------------------
# Hospital Management Routes
# ------------------------------
@app.route("/api/hospitals", methods=["GET"])
def get_hospitals():
    hospitals = Hospital.query.all()
    return jsonify([
        {
            "id": h.id,
            "name": h.name,
            "address": h.address,
            "phone": h.phone,
            "city": h.city,
            "state": h.state,
            "location": h.location,
            "service": h.service,
            "notes": h.notes,
            "doctor": h.doctor
        }
        for h in hospitals
    ])

@app.route("/api/hospitals", methods=["POST"])
def add_hospital():
    data = request.get_json()
    name = data.get("name") or f"{data.get('city', 'Nakuru')} Hospital"
    if Hospital.query.filter_by(name=name).first():
        return jsonify({"error": "Hospital name already exists"}), 400

    new_hospital = Hospital(
        name=name,
        address=data.get("address", data.get("location", "")),
        phone=data.get("phone", "N/A"),
        city=data.get("city", "Nakuru"),
        state=data.get("state", "Nakuru"),
        location=data.get("location", ""),
        service=data.get("service", ""),
        notes=data.get("notes"),
        doctor=data.get("doctor", "")
    )
    db.session.add(new_hospital)
    db.session.commit()
    return jsonify({"message": "Hospital added successfully", "hospital_id": new_hospital.id}), 201

@app.route("/api/hospitals/<int:hospital_id>", methods=["GET"])
def get_hospital(hospital_id):
    hospital = Hospital.query.get_or_404(hospital_id)
    return jsonify({
        "id": hospital.id,
        "name": hospital.name,
        "address": hospital.address,
        "phone": hospital.phone,
        "city": hospital.city,
        "state": hospital.state,
        "location": hospital.location,
        "service": hospital.service,
        "notes": hospital.notes,
        "doctor": hospital.doctor
    })

@app.route("/api/hospitals/<int:hospital_id>", methods=["PUT"])
def update_hospital(hospital_id):
    hospital = Hospital.query.get_or_404(hospital_id)
    data = request.get_json()
    hospital.name = data.get("name", hospital.name)
    hospital.city = data.get("city", hospital.city)
    hospital.location = data.get("location", hospital.location)
    hospital.service = data.get("service", hospital.service)
    hospital.notes = data.get("notes", hospital.notes)
    hospital.doctor = data.get("doctor", hospital.doctor)
    db.session.commit()
    return jsonify({"message": "Hospital updated successfully"})

@app.route("/api/hospitals/<int:hospital_id>", methods=["DELETE"])
def delete_hospital(hospital_id):
    hospital = Hospital.query.get_or_404(hospital_id)
    if getattr(hospital, 'doctors', None) and len(hospital.doctors) > 0:
        return jsonify({"error": "Cannot delete hospital while doctors are still assigned."}), 400
    db.session.delete(hospital)
    db.session.commit()
    return jsonify({"message": "Hospital deleted successfully"})

# ------------------------------
# User Management Routes
# ------------------------------
@app.route("/api/users", methods=["GET"])
def get_users():
    role = request.args.get('role')
    if role:
        users = User.query.filter_by(role=role).all()
    else:
        users = User.query.all()
    return jsonify([
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "status": u.status
        }
        for u in users
    ])

@app.route("/api/users/register", methods=["POST"])
def register_user():
    data = request.get_json()
    role = data.get('role', 'patient')
    new_user = User(
        name=data["name"],
        email=data["email"],
        password=generate_password_hash(data["password"]),
        role=role
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": "User registered successfully", "id": new_user.id})

@app.route("/api/users/<int:user_id>/toggle-status", methods=["POST"])
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    if user.status == 'pending':
        user.status = 'approved'
    elif user.status == 'approved':
        user.status = 'rejected'
    elif user.status == 'rejected':
        user.status = 'pending'
    else:
        user.status = 'pending' 
    db.session.commit()
    return jsonify({"message": "User status updated"})

@app.route("/api/users/<int:user_id>/reset-password", methods=["POST"])
def reset_user_password(user_id):
    data = request.get_json()
    user = User.query.get_or_404(user_id)
    user.password = generate_password_hash(data["password"])
    db.session.commit()
    return jsonify({"message": "Password reset successfully"})

@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    try:
        Appointment.query.filter_by(user_id=user.id).delete()
        Medication.query.filter_by(user_id=user.id).delete()
        Symptom.query.filter_by(user_id=user.id).delete()
        MedicalProfile.query.filter_by(user_id=user.id).delete()
        DoctorPatient.query.filter_by(patient_id=user.id).delete()
        DoctorAppointment.query.filter_by(patient_id=user.id).delete()
        Prescription.query.filter_by(patient_id=user.id).delete()
        ConsultationNote.query.filter_by(patient_id=user.id).delete()

        db.session.delete(user)
        db.session.commit()
        return jsonify({"message": "User deleted successfully"})
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({"error": "Unable to delete user because related records exist."}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# ------------------------------
# Doctor Management Routes
# ------------------------------
@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    doctors = Doctor.query.all()
    return jsonify([
        {
            "id": d.id,
            "first_name": d.first_name,
            "last_name": d.last_name,
            "email": d.email,
            "specialization": d.specialization,
            "license_number": d.license_number,
            "phone": d.phone,
            "hospital_id": d.hospital_id,
            "hospital_name": d.hospital.name if d.hospital else "Unknown Hospital",
            "hospital_location": d.hospital.location if d.hospital else "Location not specified",
            "hospital_city": d.hospital.city if d.hospital else "Nakuru",
            "hospital_service": d.hospital.service if d.hospital else "General Healthcare",
            "hospital_notes": d.hospital.notes if d.hospital else "Professional medical care"
        }
        for d in doctors
    ])

@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    d = Doctor.query.get_or_404(doctor_id)
    return jsonify({
        "id": d.id,
        "first_name": d.first_name,
        "last_name": d.last_name,
        "email": d.email,
        "specialization": d.specialization,
        "license_number": d.license_number,
        "phone": d.phone,
        "hospital_id": d.hospital_id,
        "hospital_name": d.hospital.name if d.hospital else "Unknown Hospital"
    })

@app.route("/api/doctors/<int:doctor_id>", methods=["PUT"])
def update_doctor(doctor_id):
    data = request.get_json()
    doctor = Doctor.query.get_or_404(doctor_id)

    doctor.first_name = data.get("first_name", doctor.first_name)
    doctor.last_name = data.get("last_name", doctor.last_name)
    doctor.email = data.get("email", doctor.email)
    doctor.license_number = data.get("license_number", doctor.license_number)
    doctor.phone = data.get("phone", doctor.phone)
    doctor.specialization = data.get("specialization", doctor.specialization)

    password = data.get("password")
    if password:
        doctor.password = generate_password_hash(password)

    hospital_name = data.get("hospital_name")
    if hospital_name:
        hospital = Hospital.query.filter_by(name=hospital_name).first()
        if not hospital:
            hospital = Hospital(
                name=hospital_name,
                address="To be updated",
                phone="To be updated",
                city="Nakuru",
                state="Nakuru",
                location=hospital_name,
                service="General Healthcare",
                notes="Created via admin update",
                doctor=f"Dr. {doctor.first_name} {doctor.last_name}"
            )
            db.session.add(hospital)
            db.session.commit()
        doctor.hospital_id = hospital.id

    db.session.commit()
    return jsonify({"message": "Doctor updated successfully"})

@app.route("/api/doctors/register", methods=["POST"])
def register_doctor():
    data = request.get_json()

    # Validate required fields
    required_fields = ["first_name", "last_name", "email", "password", "license_number", "phone", "hospital_name", "specialization"]
    missing = [field for field in required_fields if not data.get(field)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    hospital_name = data.get("hospital_name")
    hospital = Hospital.query.filter_by(name=hospital_name).first()
    if not hospital:
        hospital = Hospital(
            name=hospital_name,
            address="To be updated",
            phone="To be updated",
            city="Nakuru",
            state="Nakuru",
            location=hospital_name,
            service="General Healthcare",
            notes="Created via admin registration",
            doctor=f"Dr. {data['first_name']} {data['last_name']}"
        )
        db.session.add(hospital)
        db.session.commit()

    if Doctor.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Doctor already exists with this email"}), 400
    if Doctor.query.filter_by(license_number=data["license_number"]).first():
        return jsonify({"error": "License number already registered"}), 400

    new_doctor = Doctor(
        first_name=data["first_name"],
        last_name=data["last_name"],
        email=data["email"],
        password=generate_password_hash(data["password"]),
        license_number=data["license_number"],
        phone=data["phone"],
        hospital_id=hospital.id,
        specialization=data["specialization"]
    )
    db.session.add(new_doctor)
    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({"error": "Database integrity error: email or license number already exists"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    return jsonify({"message": "Doctor registered successfully", "id": new_doctor.id}), 201

@app.route("/api/doctors/<int:doctor_id>", methods=["DELETE"])
def delete_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    # Remove dependent records explicitly to avoid foreign key constraint failures.
    DoctorPatient.query.filter_by(doctor_id=doctor_id).delete()
    DoctorAppointment.query.filter_by(doctor_id=doctor_id).delete()
    Prescription.query.filter_by(doctor_id=doctor_id).delete()
    ConsultationNote.query.filter_by(doctor_id=doctor_id).delete()

    db.session.delete(doctor)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    return jsonify({"message": "Doctor deleted successfully"})

# ------------------------------
# Prescription Management Routes
# ------------------------------
@app.route("/api/prescriptions", methods=["GET"])
def get_prescriptions():
    prescriptions = Prescription.query.all()
    return jsonify([
        {
            "id": p.id,
            "patient_id": p.patient_id,
            "doctor_id": p.doctor_id,
            "patient_name": p.patient.name if p.patient else "Unknown",
            "doctor_name": p.doctor.first_name + " " + p.doctor.last_name if p.doctor else "Unknown",
            "medication_name": p.medication_name,
            "dosage": p.dosage,
            "frequency": p.frequency,
            "duration": p.duration,
            "status": p.status
        }
        for p in prescriptions
    ])

@app.route("/api/prescriptions", methods=["POST"])
def add_prescription():
    data = request.get_json()
    
    # Check if DoctorPatient relationship exists, create if not
    existing_relationship = DoctorPatient.query.filter_by(
        doctor_id=data["doctor_id"],
        patient_id=data["patient_id"]
    ).first()
    
    if not existing_relationship:
        new_relationship = DoctorPatient(
            doctor_id=data["doctor_id"],
            patient_id=data["patient_id"]
        )
        db.session.add(new_relationship)
    
    new_prescription = Prescription(
        patient_id=data["patient_id"],
        doctor_id=data["doctor_id"],
        medication_name=data["medication_name"],
        dosage=data["dosage"],
        frequency=data["frequency"],
        duration=data["duration"],
        notes=data.get("notes")
    )
    db.session.add(new_prescription)
    db.session.commit()
    return jsonify({"message": "Prescription added successfully", "id": new_prescription.id})

@app.route("/api/prescriptions/<int:prescription_id>", methods=["GET"])
def get_prescription(prescription_id):
    prescription = Prescription.query.get_or_404(prescription_id)
    return jsonify({
        "id": prescription.id,
        "patient_id": prescription.patient_id,
        "doctor_id": prescription.doctor_id,
        "patient_name": prescription.patient.name if prescription.patient else "Unknown",
        "doctor_name": prescription.doctor.first_name + " " + prescription.doctor.last_name if prescription.doctor else "Unknown",
        "medication_name": prescription.medication_name,
        "dosage": prescription.dosage,
        "frequency": prescription.frequency,
        "duration": prescription.duration,
        "status": prescription.status,
        "notes": prescription.notes
    })

@app.route("/api/prescriptions/<int:prescription_id>", methods=["PUT"])
def update_prescription(prescription_id):
    prescription = Prescription.query.get_or_404(prescription_id)
    data = request.get_json()
    prescription.patient_id = data.get("patient_id", prescription.patient_id)
    prescription.doctor_id = data.get("doctor_id", prescription.doctor_id)
    prescription.medication_name = data.get("medication_name", prescription.medication_name)
    prescription.dosage = data.get("dosage", prescription.dosage)
    prescription.frequency = data.get("frequency", prescription.frequency)
    prescription.duration = data.get("duration", prescription.duration)
    prescription.notes = data.get("notes", prescription.notes)
    db.session.commit()
    return jsonify({"message": "Prescription updated successfully"})

# ------------------------------
# Cleanup Route
# ------------------------------
@app.route("/api/cleanup", methods=["POST"])
def cleanup_database():
    # Clean up past cancelled appointments
    today_str = datetime.now().date().isoformat()
    Appointment.query.filter(
        Appointment.status == 'cancelled',
        Appointment.preferred_date < today_str
    ).delete()
    DoctorAppointment.query.filter(
        DoctorAppointment.status == 'cancelled',
        DoctorAppointment.appointment_date < datetime.now()
    ).delete()
    db.session.commit()
    return jsonify({"message": "Database cleanup completed"})

# ------------------------------
# Run App
# ------------------------------
if __name__ == "__main__":
    with app.app_context():
        app.run(debug=True)
