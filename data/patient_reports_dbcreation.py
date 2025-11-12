import sqlite3
import json

# Load JSON data
with open('patient_reports.json', 'r') as f:
    patients = json.load(f)

# Connect to SQLite database (or create it)
conn = sqlite3.connect('patients.db')
cursor = conn.cursor()

# Create table
cursor.execute('''
CREATE TABLE IF NOT EXISTS patient_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name TEXT,
    discharge_date TEXT,
    primary_diagnosis TEXT,
    medications TEXT,
    dietary_restrictions TEXT,
    follow_up TEXT,
    warning_signs TEXT,
    discharge_instructions TEXT
)
''')

# Insert data into the table
for patient in patients:
    cursor.execute('''
    INSERT INTO patient_reports (
        patient_name,
        discharge_date,
        primary_diagnosis,
        medications,
        dietary_restrictions,
        follow_up,
        warning_signs,
        discharge_instructions
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        patient['patient_name'],
        patient['discharge_date'],
        patient['primary_diagnosis'],
        json.dumps(patient['medications']), 
        patient['dietary_restrictions'],
        patient['follow_up'],
        patient['warning_signs'],
        patient['discharge_instructions']
    ))

conn.commit()
conn.close()

print("Database created and patient reports inserted successfully!")
