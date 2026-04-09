# appointment_routes.py
from flask import Blueprint, request, jsonify
from models import Appointment, DoctorAppointment, DoctorPatient, Doctor, db
from datetime import datetime, date

appointments_bp = Blueprint('appointments', __name__, url_prefix='/appointments')

# ------------------------
# Create Appointment
# ------------------------
@appointments_bp.route('', methods=['POST'])
def create_appointment():
    data = request.get_json()
    try:
        new_appt = Appointment(
            user_id=int(data['user_id']),
            full_name=data['full_name'],
            phone=data['phone'],
            email=data['email'],
            hospital=data['hospital'],
            doctor=data['doctor'],
            doctor_id=int(data['doctor_id']),
            preferred_date=data['preferred_date'],
            preferred_time=data['preferred_time'],
            status='pending'
        )
        db.session.add(new_appt)
        db.session.commit()
        return jsonify({'message': 'Appointment added successfully!', 'id': new_appt.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': str(e)}), 500

# ------------------------
# Get all upcoming appointments (admin)
# ------------------------
@appointments_bp.route('/upcoming', methods=['GET'])
def get_all_upcoming_appointments():
    today = date.today().isoformat()
    appointments = Appointment.query.filter(
        Appointment.preferred_date >= today,
        Appointment.status != 'cancelled'
    ).order_by(Appointment.preferred_date).all()

    return jsonify(
        [{
            "id": a.id,
            "user_id": a.user_id,
            "full_name": a.full_name,
            "phone": a.phone,
            "email": a.email,
            "hospital": a.hospital,
            "doctor": a.doctor,
            "doctor_id": getattr(a, 'doctor_id', None),
            "preferred_date": a.preferred_date,
            "preferred_time": a.preferred_time,
            "status": a.status,
            "notes": getattr(a, "notes", "")
        } for a in appointments ])
    

# ------------------------
# Delete Appointment
# ------------------------
@appointments_bp.route('', methods=['DELETE'])
def delete_appointment():
    data = request.get_json()
    appt_id = data.get('appointment_id')
    appt = Appointment.query.get(appt_id)
    if not appt:
        return jsonify({'message': 'Appointment not found'}), 404
    db.session.delete(appt)
    db.session.commit()
    return jsonify({'message': 'Appointment deleted successfully'})

# ------------------------
# Update Appointment
# ------------------------
@appointments_bp.route('/<int:appt_id>', methods=['PUT'])
def update_appointment(appt_id):
    data = request.get_json()
    appt = Appointment.query.get(appt_id)
    if not appt:
        return jsonify({'message': 'Appointment not found'}), 404

    try:
        appt.full_name = data.get('full_name', appt.full_name)
        appt.phone = data.get('phone', appt.phone)
        appt.email = data.get('email', appt.email)
        appt.hospital = data.get('hospital', appt.hospital)
        appt.doctor = data.get('doctor', appt.doctor)
        appt.doctor_id = data.get('doctor_id', appt.doctor_id)
        appt.preferred_date = data.get('preferred_date', appt.preferred_date)
        appt.preferred_time = data.get('preferred_time', appt.preferred_time)
        appt.status = data.get('status', appt.status)

        db.session.commit()
        return jsonify({'message': 'Appointment updated successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': str(e)}), 500