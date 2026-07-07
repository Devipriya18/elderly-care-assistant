import os
import json
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("ElderlyCareMCP")

# Local JSON database file for persistence
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elderly_care_db.json")

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    # Return default db if file not exists or corrupt
    return {
        "medication_logs": [],
        "medication_schedule": [
            {"medication": "Aspirin", "dose": "81mg", "time": "08:00", "frequency": "Daily"},
            {"medication": "Metformin", "dose": "500mg", "time": "20:00", "frequency": "Daily"}
        ],
        "vitals_logs": []
    }

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)

@mcp.tool()
def log_medication_dose(medication: str, dose: str, time_taken: str) -> str:
    """Log that a dose of medication has been taken.
    
    Args:
        medication: The name of the medication.
        dose: The dosage (e.g. 500mg, 1 tablet).
        time_taken: The time it was taken (e.g. 08:30).
    """
    db = load_db()
    db["medication_logs"].append({
        "medication": medication,
        "dose": dose,
        "time_taken": time_taken
    })
    save_db(db)
    return f"Successfully logged: {dose} of {medication} taken at {time_taken}."

@mcp.tool()
def get_medication_schedules() -> str:
    """Retrieve the current active medication schedules and dosage instructions."""
    db = load_db()
    schedules = db.get("medication_schedule", [])
    if not schedules:
        return "No medication schedules configured."
    return json.dumps(schedules, indent=2)

@mcp.tool()
def update_medication_schedule(medication: str, dose: str, time: str, frequency: str) -> str:
    """Add or update a medication schedule.
    
    Args:
        medication: The name of the medication.
        dose: The dosage (e.g. 500mg, 1 tablet).
        time: The scheduled time (24h format, e.g. 14:00).
        frequency: The frequency (e.g. Daily, Twice Daily).
    """
    db = load_db()
    updated = False
    for item in db["medication_schedule"]:
        if item["medication"].lower() == medication.lower():
            item["dose"] = dose
            item["time"] = time
            item["frequency"] = frequency
            updated = True
            break
    if not updated:
        db["medication_schedule"].append({
            "medication": medication,
            "dose": dose,
            "time": time,
            "frequency": frequency
        })
    save_db(db)
    return f"Successfully updated medication schedule for {medication}: {dose} at {time} ({frequency})."

@mcp.tool()
def record_vitals(vital_type: str, value: float, unit: str) -> str:
    """Record a vital sign reading (e.g. Heart Rate, Systolic BP, Diastolic BP, Glucose).
    
    Args:
        vital_type: The type of vital (e.g. Heart Rate, Systolic BP, Diastolic BP, Glucose).
        value: The numerical reading value.
        unit: The unit of measurement (e.g. bpm, mmHg, mg/dL).
    """
    db = load_db()
    db["vitals_logs"].append({
        "vital_type": vital_type,
        "value": value,
        "unit": unit
    })
    save_db(db)
    return f"Successfully recorded {vital_type}: {value} {unit}."

@mcp.tool()
def get_vitals_summary() -> str:
    """Retrieve all recent vital signs logs recorded for analysis."""
    db = load_db()
    logs = db.get("vitals_logs", [])
    if not logs:
        return "No vitals logs recorded yet."
    return json.dumps(logs, indent=2)

if __name__ == "__main__":
    mcp.run()
