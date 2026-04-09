// appointment.js
document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("appointmentForm");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        // Get form values
        const user_id = document.getElementById("user_id").value || localStorage.getItem('user_id');
        const full_name = document.getElementById("full_name").value;
        const phone = document.getElementById("phone").value;
        const email = document.getElementById("email").value;
        const hospital = document.getElementById("hospital").value;
        const doctor = document.getElementById("doctor").value;
        const doctor_id = document.getElementById("doctor_id").value;
        const preferred_date = document.getElementById("preferred_date").value;
        const preferred_time = document.getElementById("preferred_time").value;

        // Validate required fields
        if (!user_id || !full_name || !phone || !email || !hospital || !doctor || !doctor_id || !preferred_date || !preferred_time) {
            alert("All fields are required!");
            return;
        }

        const appointmentData = {
            user_id: parseInt(user_id, 10),
            full_name: full_name.trim(),
            phone: phone.trim(),
            email: email.trim(),
            hospital: hospital.trim(),
            doctor: doctor.trim(),
            doctor_id: parseInt(doctor_id, 10),
            preferred_date,
            preferred_time
        };

        console.log("Sending:", appointmentData);

        try {
            const response = await fetch("http://127.0.0.1:5000/appointments", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(appointmentData)
            });

            const result = await response.json();

            if (response.ok) {
                alert(result.message || "Appointment booked successfully!");
                form.reset();
            } else {
                alert(result.message || "Error: " + JSON.stringify(result));
            }
        } catch (err) {
            console.error("Error:", err);
            alert("Server error. Check console.");
        }
    });
});