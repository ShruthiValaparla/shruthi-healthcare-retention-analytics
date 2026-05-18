"""Generate a realistic synthetic dataset for the healthcare retention project.

Outputs three CSVs:
- patients.csv      ~50K rows
- providers.csv     ~120 rows
- appointments.csv  ~250K rows over 18 months

Design notes:
- Patient signup distribution is skewed: more recent months have higher acquisition.
- Churn is encoded structurally: ~30% of patients have only 1 visit; another ~20%
  drop off after 2-3. This gives realistic cohort retention curves.
- Appointment status follows a multi-stage funnel: booked → confirmed → attended
  → follow-up booked, with realistic dropout rates at each stage.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True, parents=True)

SEED = 42
random.seed(SEED); np.random.seed(SEED)
fake = Faker(); Faker.seed(SEED)

START = datetime(2023, 1, 1)
END = datetime(2024, 6, 30)
MONTHS = pd.date_range(START, END, freq="MS")


def generate_providers(n: int = 120) -> pd.DataFrame:
    specialties = ["Cardiology", "Dermatology", "Endocrinology", "Family Medicine",
                   "Gastroenterology", "Neurology", "Orthopedics", "Pediatrics",
                   "Psychiatry", "Pulmonology"]
    rows = []
    for i in range(n):
        rows.append({
            "provider_id": i + 1,
            "provider_name": fake.name(),
            "specialty": random.choice(specialties),
            "joined_date": fake.date_between(start_date="-5y", end_date="-1y"),
        })
    return pd.DataFrame(rows)


def generate_patients(n: int = 50_000) -> pd.DataFrame:
    """Skew acquisition toward more recent months."""
    weights = np.linspace(0.5, 1.5, len(MONTHS))
    weights /= weights.sum()
    counts = (weights * n).astype(int)
    counts[-1] += n - counts.sum()  # fix rounding

    rows = []
    pid = 1
    for month, k in zip(MONTHS, counts):
        for _ in range(k):
            signup_dt = month + timedelta(days=random.randint(0, 27))
            rows.append({
                "patient_id": pid,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": f"patient{pid}@example.com",
                "date_of_birth": fake.date_of_birth(minimum_age=1, maximum_age=92),
                "gender": random.choice(["F", "M", "Other"]),
                "zip_code": fake.zipcode(),
                "insurance_type": random.choice(
                    ["Medicare", "Medicaid", "Commercial", "Self-pay"]
                ),
                "signup_date": signup_dt.date(),
            })
            pid += 1
    return pd.DataFrame(rows)


def generate_appointments(patients: pd.DataFrame, providers: pd.DataFrame) -> pd.DataFrame:
    """Each patient gets 1–8 appointments with realistic dropout."""
    rng = np.random.default_rng(SEED)
    rows = []
    appt_id = 1
    for _, p in patients.iterrows():
        # Number of appointments: heavy-tailed
        n_appts = int(rng.choice([1, 2, 3, 4, 5, 6, 7, 8],
                                 p=[0.30, 0.18, 0.16, 0.12, 0.10, 0.08, 0.04, 0.02]))
        signup = pd.to_datetime(p["signup_date"])
        last_appt = signup
        for visit_seq in range(1, n_appts + 1):
            # Days between visits: short cycle for new patients, lengthens later
            gap = max(1, int(rng.gamma(shape=2.0, scale=20 + visit_seq * 5)))
            appt_dt = last_appt + timedelta(days=gap)
            if appt_dt > END:
                break

            # Funnel: booked → confirmed (85%) → attended (78% of confirmed) → follow-up (60% of attended)
            booked_at = appt_dt - timedelta(days=random.randint(3, 21))
            confirmed_at = booked_at + timedelta(days=random.randint(0, 5)) \
                if rng.random() < 0.85 else None
            attended_at = appt_dt if (confirmed_at is not None and rng.random() < 0.78) else None
            followup_booked_at = (attended_at + timedelta(days=random.randint(7, 60))) \
                if (attended_at is not None and rng.random() < 0.60) else None

            status = "completed" if attended_at else (
                "no_show" if confirmed_at else "cancelled"
            )

            rows.append({
                "appointment_id": appt_id,
                "patient_id": p["patient_id"],
                "provider_id": int(rng.choice(providers["provider_id"])),
                "appointment_date": appt_dt.date(),
                "booked_at": booked_at.date(),
                "confirmed_at": confirmed_at.date() if confirmed_at else None,
                "attended_at": attended_at.date() if attended_at else None,
                "followup_booked_at": followup_booked_at.date() if followup_booked_at else None,
                "status": status,
            })
            appt_id += 1
            last_appt = appt_dt
    return pd.DataFrame(rows)


def main() -> None:
    print("Generating providers…")
    providers = generate_providers()
    providers.to_csv(DATA_DIR / "providers.csv", index=False)

    print("Generating 50K patients…")
    patients = generate_patients()
    patients.to_csv(DATA_DIR / "patients.csv", index=False)

    print("Generating appointments…")
    appts = generate_appointments(patients, providers)
    appts.to_csv(DATA_DIR / "appointments.csv", index=False)

    print(f"\nDone. Patients: {len(patients):,} | Providers: {len(providers):,} | "
          f"Appointments: {len(appts):,}")


if __name__ == "__main__":
    main()
