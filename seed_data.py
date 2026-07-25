"""
Seed the database with a demo admin account, sample officers, and
representative crime records / FIRs / missing persons / stolen vehicles
across a few Karnataka districts, then builds the RAG vector index.

Run with:  python -m app.seed_data
"""
import random
from datetime import datetime, timedelta

from app.database import Base, engine, SessionLocal
from app.models.user import User, UserRole
from app.models.crime_record import CrimeRecord
from app.models.fir import FIR
from app.models.missing_person import MissingPerson
from app.models.stolen_vehicle import StolenVehicle
from app.security import hash_password, encrypt_field
from app.ai.rag_engine import get_rag_engine, DocChunk

DISTRICTS = ["Bengaluru Urban", "Mysuru", "Mangaluru", "Hubballi-Dharwad", "Belagavi"]
CRIME_TYPES = [
    ("Theft", ["Chain Snatching", "Shoplifting", "Pickpocketing"]),
    ("Cybercrime", ["Phishing", "OTP Fraud", "Online Job Scam"]),
    ("Robbery", ["Armed Robbery", "House Break-in"]),
    ("Assault", ["Simple Assault", "Grievous Hurt"]),
    ("Vehicle Theft", ["Two-Wheeler Theft", "Car Theft"]),
]


def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database already seeded. Skipping.")
            return

        # --- Users ---
        admin = User(
            badge_id="KSP-ADMIN-001", full_name="System Administrator",
            email="admin@ksp.gov.in", hashed_password=hash_password("Admin@12345"),
            role=UserRole.ADMIN, district=None,
        )
        supervisor = User(
            badge_id="KSP-SUP-001", full_name="D. Ramesh (Supervisor)",
            email="supervisor@ksp.gov.in", hashed_password=hash_password("Super@12345"),
            role=UserRole.SUPERVISOR, district=None,
        )
        officers = []
        for i, district in enumerate(DISTRICTS, start=1):
            officers.append(User(
                badge_id=f"KSP-INV-{i:03d}", full_name=f"Officer {district.split()[0]} {i}",
                email=f"officer{i}@ksp.gov.in", hashed_password=hash_password("Officer@12345"),
                role=UserRole.INVESTIGATOR, district=district,
            ))
        analyst = User(
            badge_id="KSP-ANL-001", full_name="Crime Analyst",
            email="analyst@ksp.gov.in", hashed_password=hash_password("Analyst@12345"),
            role=UserRole.ANALYST, district=None,
        )
        db.add_all([admin, supervisor, analyst, *officers])
        db.commit()

        rag_docs = []

        # --- Crime records + FIRs ---
        fir_counter = 4500
        for i in range(60):
            district = random.choice(DISTRICTS)
            crime_type, subtypes = random.choice(CRIME_TYPES)
            sub_type = random.choice(subtypes)
            days_ago = random.randint(0, 400)
            date_reported = datetime.utcnow() - timedelta(days=days_ago)
            status = random.choice(["Under Investigation", "Closed", "Chargesheeted"])

            record = CrimeRecord(
                crime_type=crime_type, sub_type=sub_type, district=district,
                police_station=f"{district.split()[0]} PS {random.randint(1,5)}",
                location_desc=f"Near {sub_type} hotspot, {district}",
                latitude=12.9 + random.uniform(-0.5, 0.5),
                longitude=77.5 + random.uniform(-0.5, 0.5),
                date_reported=date_reported,
                date_occurred=date_reported - timedelta(hours=random.randint(1, 48)),
                status=status,
                severity=random.choice(["Low", "Medium", "High"]),
                description=f"{crime_type} ({sub_type}) reported in {district}. Preliminary report filed.",
                victim_count=random.randint(1, 3),
                property_loss_value=round(random.uniform(2000, 150000), 2) if crime_type != "Assault" else None,
            )
            db.add(record)
            db.flush()

            fir_counter += 1
            officer = next((o for o in officers if o.district == district), officers[0])
            fir_number = f"FIR/{fir_counter}/2025"
            fir = FIR(
                fir_number=fir_number,
                crime_record_id=record.id,
                complainant_name=f"Complainant {i+1}",
                complainant_contact_enc=encrypt_field(f"98765{i:05d}"),
                sections_applied="IPC 379" if crime_type == "Theft" else "IT Act 66C" if crime_type == "Cybercrime" else "IPC 392",
                police_station=record.police_station,
                district=district,
                filed_date=date_reported,
                investigating_officer_id=officer.id,
                status="Registered" if status == "Under Investigation" else "Closed",
                summary=f"{crime_type} case involving {sub_type.lower()} in {district}. Investigation assigned to {officer.full_name}.",
            )
            db.add(fir)
            db.flush()

            rag_docs.append(DocChunk(
                doc_id=f"fir:{fir.id}", doc_type="fir", reference=fir.fir_number,
                text=f"FIR {fir.fir_number}: {crime_type} ({sub_type}) at {record.police_station}, {district}. "
                     f"Status: {fir.status}. Investigating officer: {officer.full_name}. {fir.summary}",
                district=district,
            ))
            rag_docs.append(DocChunk(
                doc_id=f"crime:{record.id}", doc_type="crime_record", reference=str(record.id),
                text=record.description, district=district,
            ))

        # --- Missing persons ---
        for i in range(10):
            district = random.choice(DISTRICTS)
            mp = MissingPerson(
                case_number=f"MP/{2025}/{100+i}",
                full_name=f"Missing Person {i+1}",
                age=random.randint(8, 65),
                gender=random.choice(["Male", "Female"]),
                last_seen_location=f"{district} bus stand",
                district=district,
                description="Last seen wearing casual clothes.",
                status=random.choice(["Missing", "Found Safe"]),
            )
            db.add(mp)

        # --- Stolen vehicles ---
        for i in range(15):
            district = random.choice(DISTRICTS)
            sv = StolenVehicle(
                fir_number=f"FIR/{4500+i}/2025",
                registration_number=f"KA{random.randint(1,50):02d}AB{random.randint(1000,9999)}",
                vehicle_type=random.choice(["Two-wheeler", "Car"]),
                make_model=random.choice(["Honda Activa", "Hero Splendor", "Maruti Swift"]),
                color=random.choice(["Black", "White", "Red", "Blue"]),
                district=district,
                stolen_date=datetime.utcnow() - timedelta(days=random.randint(1, 200)),
                status=random.choice(["Stolen", "Recovered"]),
            )
            db.add(sv)

        db.commit()

        # --- Build RAG index ---
        get_rag_engine().rebuild(rag_docs)

        print("Seed complete.")
        print("Admin login: admin@ksp.gov.in / Admin@12345")
        print("Supervisor login: supervisor@ksp.gov.in / Super@12345")
        print("Analyst login: analyst@ksp.gov.in / Analyst@12345")
        for idx, o in enumerate(officers, start=1):
            print(f"Officer login ({o.district}): {o.email} / Officer@12345")

    finally:
        db.close()


if __name__ == "__main__":
    run()
