import json
from faker import Faker
import random
from datetime import datetime, timedelta
import os
import logging

# --- Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data")   
OUTPUT_FILE = os.path.join(DATA_DIR, "patient_reports.json")
from .logger_config import logger
logger.info("This will go to the same system_log.log and console.")


fake = Faker()
os.makedirs(DATA_DIR, exist_ok=True)

#---------------------------------------
#  Generates dummy patient discharge report.
#-----------------------------------------

def generate_report(patient_name=None):
    name = patient_name if patient_name else fake.name()
    discharge_date = fake.date_between(start_date="-6m", end_date="today").strftime("%Y-%m-%d")

    diagnoses = [
        "Chronic Kidney Disease Stage 3",
        "Hypertensive Nephrosclerosis",
        "Diabetic Nephropathy (Stage 4)",
        "ESRD - New Dialysis Access",
    ]
    primary_diagnosis = random.choice(diagnoses)

    med_sets = {
        "CKD Stage 3": ["Lisinopril 10mg daily", "Furosemide 20mg twice daily"],
        "Hypertensive Nephrosclerosis": ["Amlodipine 5mg daily", "Metoprolol Succinate 50mg daily"],
        "Diabetic Nephropathy (Stage 4)": ["Insulin Glargine 30 units nightly", "Dapagliflozin 10mg daily"],
        "ESRD - New Dialysis Access": ["Aspirin 81mg daily", "Dialysis 3x per week starting Monday"],
    }

    medications = med_sets.get(primary_diagnosis.split("(")[0].strip(), med_sets["CKD Stage 3"])
    dietary_options = [
        "Low sodium (2g/day), fluid restriction (1.5L/day)",
        "Diabetic diet, low potassium (< 2g/day)",
        "Fluid restriction (1L/day), strictly avoid NSAIDs",
    ]
    dietary_restrictions = random.choice(dietary_options)
    follow_up_date = (datetime.strptime(discharge_date, "%Y-%m-%d") + timedelta(days=random.randint(7, 28))).strftime("%Y-%m-%d")

    return {
        "patient_name": name,
        "discharge_date": discharge_date,
        "primary_diagnosis": primary_diagnosis,
        "medications": medications,
        "dietary_restrictions": dietary_restrictions,
        "follow_up": f"Nephrology clinic on {follow_up_date}",
        "warning_signs": "Swelling in legs/ankles, sudden shortness of breath, sudden weight gain (> 5 lbs/day).",
        "discharge_instructions": "Monitor BP and weight daily. Call clinic immediately for any warning signs.",
    }


def generate_patient_reports(num_reports: int = 28):
    reports = [generate_report() for _ in range(num_reports - 2)]
    reports.append(generate_report(patient_name="Test User John Smith"))
    reports.append(generate_report(patient_name="Test User Alice Johnson"))

    try:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(reports, f, indent=4)
        logger.info(f"Generated {len(reports)} patient reports and saved to '{OUTPUT_FILE}'.")
    except Exception as e:
        logger.error(f" Error saving data: {e}")


if __name__ == "__main__":
    generate_patient_reports()
