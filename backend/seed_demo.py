"""One-off script to load demo data: 3 hospitals + 3 patients with visit
history and reports, for showing the app end-to-end without manual setup.

Usage:
    python seed_demo.py
"""

import os
from datetime import date

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import Encounter, Hospital, Report, User

def _render_pdf_bytes(lines: list[str]) -> bytes:
    """Builds a real, readable single-page PDF from plain text lines, so
    Gemini's "Analyze with AI" has actual content to read on demo reports -
    a placeholder/empty PDF gets rejected by the API with a 400."""
    import io

    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica", 11)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.showPage()
    c.save()
    return buffer.getvalue()


def make_report_file(ehr_id: str, stored_filename: str, lines: list[str]) -> bytes:
    patient_dir = os.path.join(settings.upload_dir, ehr_id)
    os.makedirs(patient_dir, exist_ok=True)
    pdf_bytes = _render_pdf_bytes(lines)
    with open(os.path.join(patient_dir, stored_filename), "wb") as f:
        f.write(pdf_bytes)
    return pdf_bytes


def main():
    os.makedirs(settings.upload_dir, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(User).filter(User.email == settings.admin_email).first() is None:
            db.add(
                User(
                    email=settings.admin_email,
                    password_hash=hash_password(settings.admin_password),
                    full_name="Platform Administrator",
                    role="admin",
                )
            )
            db.commit()

        hospitals_data = [
            ("KIMS Hospital", "Hyderabad", "HOSP-HYD-001", "staff@kims.com"),
            ("Yashoda Hospital", "Hyderabad", "HOSP-HYD-002", "staff@yashoda.com"),
            ("Apollo Hospital", "Hyderabad", "HOSP-HYD-003", "staff@apollo.com"),
        ]
        hospitals = {}
        for name, location, code, staff_email in hospitals_data:
            hospital = db.query(Hospital).filter(Hospital.hospital_code == code).first()
            if hospital is None:
                hospital = Hospital(name=name, location=location, hospital_code=code)
                db.add(hospital)
                db.flush()
            hospitals[name] = hospital

            if db.query(User).filter(User.email == staff_email).first() is None:
                db.add(
                    User(
                        email=staff_email,
                        password_hash=hash_password("Hospital@123"),
                        full_name=f"{name} Staff",
                        role="hospital",
                        hospital_id=hospital.id,
                    )
                )
        db.commit()

        def create_patient(email, name, age, gender, phone, blood_type, ehr_id):
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                return existing
            patient = User(
                email=email,
                password_hash=hash_password("Patient@123"),
                full_name=name,
                role="patient",
                ehr_id=ehr_id,
                age=age,
                gender=gender,
                phone=phone,
                blood_type=blood_type,
            )
            db.add(patient)
            db.flush()
            return patient

        ravi = create_patient(
            "ravi@example.com", "Ravi Kumar", 42, "male", "+91 9876543210", "O+", "EHR-2026-674574"
        )
        priya = create_patient(
            "priya@example.com", "Priya Singh", 29, "female", "+91 9823456781", "A+", "EHR-2026-789456"
        )
        amit = create_patient(
            "amit@example.com", "Amit Patel", 55, "male", "+91 9812345670", "B+", "EHR-2026-321987"
        )
        db.commit()

        def add_visit(patient, hospital_name, doctor, department, diagnosis, notes, meds, visit_date, staff):
            hospital = hospitals[hospital_name]
            db.add(
                Encounter(
                    patient_id=patient.id,
                    hospital_id=hospital.id,
                    hospital_name=hospital.name,
                    created_by_id=staff.id,
                    doctor_name=doctor,
                    department=department,
                    diagnosis=diagnosis,
                    clinical_notes=notes,
                    medications=meds,
                    visit_date=visit_date,
                )
            )

        def add_report(patient, hospital_name, report_type, report_date, display_name, lines):
            stored_filename = f"seed-{patient.ehr_id}-{report_date.isoformat()}.pdf"
            pdf_bytes = make_report_file(patient.ehr_id, stored_filename, lines)
            db.add(
                Report(
                    patient_id=patient.id,
                    hospital=hospital_name,
                    report_type=report_type,
                    report_date=report_date,
                    stored_filename=stored_filename,
                    original_filename=display_name,
                    content_type="application/pdf",
                    size_bytes=len(pdf_bytes),
                )
            )

        kims_staff = db.query(User).filter(User.email == "staff@kims.com").first()
        yashoda_staff = db.query(User).filter(User.email == "staff@yashoda.com").first()
        apollo_staff = db.query(User).filter(User.email == "staff@apollo.com").first()

        if not db.query(Encounter).filter(Encounter.patient_id == ravi.id).first():
            add_visit(
                ravi, "KIMS Hospital", "Dr. Reddy", "Cardiology", "Hypertension Stage 1",
                "Blood Pressure: 150/95 mmHg", "Amlodipine | 5mg | Daily",
                date(2022, 3, 10), kims_staff,
            )
            add_visit(
                ravi, "Yashoda Hospital", "Dr. Nair", "General Medicine", "High Cholesterol",
                "Total Cholesterol: 250 mg/dL", "Atorvastatin | 10mg | Daily",
                date(2023, 6, 15), yashoda_staff,
            )
            add_visit(
                ravi, "Apollo Hospital", "Dr. Kapoor", "Endocrinology", "Type 2 Diabetes",
                "Fasting Glucose: 145 mg/dL", "Metformin | 500mg | Twice daily",
                date(2024, 1, 20), apollo_staff,
            )
            add_report(
                ravi, "KIMS Hospital", "Lab Report", date(2022, 3, 10), "Blood Pressure Report.pdf",
                [
                    "KIMS Hospital - Cardiology Lab Report",
                    "Patient: Ravi Kumar    Date: 2022-03-10",
                    "",
                    "Blood Pressure: 150/95 mmHg (elevated)",
                    "Diagnosis: Hypertension Stage 1",
                    "",
                    "Medications prescribed:",
                    "  Amlodipine 5mg - once daily",
                    "",
                    "Summary: Patient presents with elevated blood pressure consistent with",
                    "Stage 1 hypertension. Amlodipine started, follow-up in 4 weeks advised.",
                ],
            )
            add_report(
                ravi, "Yashoda Hospital", "Lab Report", date(2023, 6, 15), "Cholesterol Report.pdf",
                [
                    "Yashoda Hospital - General Medicine Lab Report",
                    "Patient: Ravi Kumar    Date: 2023-06-15",
                    "",
                    "Total Cholesterol: 250 mg/dL (high)",
                    "LDL: 165 mg/dL    HDL: 38 mg/dL",
                    "Diagnosis: Hyperlipidemia (High Cholesterol)",
                    "",
                    "Medications prescribed:",
                    "  Atorvastatin 10mg - once daily",
                    "",
                    "Summary: Lipid panel shows elevated total and LDL cholesterol.",
                    "Statin therapy initiated, dietary changes recommended.",
                ],
            )
            add_report(
                ravi, "Apollo Hospital", "Diagnostic", date(2024, 1, 20), "Diabetes Screening.pdf",
                [
                    "Apollo Hospital - Endocrinology Diagnostic Report",
                    "Patient: Ravi Kumar    Date: 2024-01-20",
                    "",
                    "Fasting Glucose: 145 mg/dL (elevated)",
                    "Diagnosis: Type 2 Diabetes Mellitus",
                    "",
                    "Medications prescribed:",
                    "  Metformin 500mg - twice daily",
                    "",
                    "Summary: Fasting glucose confirms new diagnosis of Type 2 Diabetes.",
                    "Metformin started, patient counseled on diet and exercise.",
                ],
            )

        if not db.query(Encounter).filter(Encounter.patient_id == priya.id).first():
            add_visit(
                priya, "Apollo Hospital", "Dr. Fernandes", "Obstetrics", "Routine Prenatal Checkup",
                "All vitals normal, 20 weeks", "Folic Acid | 5mg | Daily",
                date(2024, 8, 14), apollo_staff,
            )
            add_report(
                priya, "Apollo Hospital", "Diagnostic", date(2024, 8, 14), "Ultrasound Report.pdf",
                [
                    "Apollo Hospital - Obstetrics Diagnostic Report",
                    "Patient: Priya Sharma    Date: 2024-08-14",
                    "",
                    "Gestational Age: 20 weeks",
                    "Fetal heart rate: 145 bpm (normal)",
                    "Diagnosis: Normal Intrauterine Pregnancy, 20 weeks",
                    "",
                    "Medications prescribed:",
                    "  Folic Acid 5mg - once daily",
                    "",
                    "Summary: Routine anomaly scan shows normal fetal growth and",
                    "all vitals within normal range. Next checkup in 4 weeks.",
                ],
            )

        if not db.query(Encounter).filter(Encounter.patient_id == amit.id).first():
            add_visit(
                amit, "KIMS Hospital", "Dr. Verma", "Endocrinology", "Type 2 Diabetes Follow-up",
                "HbA1c 7.2%, dosage adjusted", "Metformin | 500mg | Twice daily\nGlimepiride | 2mg | Daily",
                date.today(), kims_staff,
            )
            add_report(
                amit, "KIMS Hospital", "Lab Report", date.today(), "HbA1c Lab Report.pdf",
                [
                    "KIMS Hospital - Endocrinology Lab Report",
                    f"Patient: Amit Patel    Date: {date.today().isoformat()}",
                    "",
                    "HbA1c: 7.2% (above target)",
                    "Diagnosis: Type 2 Diabetes Mellitus, follow-up",
                    "",
                    "Medications prescribed:",
                    "  Metformin 500mg - twice daily",
                    "  Glimepiride 2mg - once daily",
                    "",
                    "Summary: HbA1c remains above target despite Metformin therapy.",
                    "Glimepiride added to regimen, recheck HbA1c in 3 months.",
                ],
            )

        db.commit()
        print("Demo data loaded.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
