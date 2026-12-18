"""Frank Russo's vault, as data: the final-presentation demo patient. Nothing here is a real person.

Frank is the persona from the brand story: the man whose bill lists an MRI his ER note never
mentions. He is 71, lives in Dorchester, and his daughter Sarah keeps track from New York -
the person the Guardian writes to. Every phone number is in the 555-01xx range reserved for
fiction, the emails are on the reserved .test domain, and the member ID says DEMO.

The story the records tell, oldest first:
  * Nov 2025 annual visit: type 2 diabetes, high blood pressure, high cholesterol.
  * Mar 2026: a fall while visiting family in Pennsylvania; Hospital U's emergency
    department did a head CT and blood tests. The bill that followed (samples/bills/
    08_frank_er.txt) bills the ER visit twice and charges a lumbar MRI nothing mentions.
  * Apr 2026: palpitations, atrial fibrillation found; a blood thinner and a beta blocker.
  * HbA1c falls from 7.9 to 6.9 across four checks; eGFR drifts down from 68.
  * 20 Nov 2026: lisinopril raised to 20 mg; repeat labs asked for.
  * 10 Dec 2026: urgent care prescribes amoxicillin-clavulanate - a penicillin - to a man
    whose card says penicillin allergy. The Companion's allergy check flags it.
  * 15 Dec 2026: the repeat labs come back with potassium above range and "Recheck
    potassium in 2 days". Nothing is filed after, so the Liaison raises it as overdue.
"""

GP = "Dr. Priya Nair, Back Bay Family Practice"
CARDIO = "Dr. Elena Park, Boston Heart Associates"
ED = "Hospital U"
URGENT = "CityCare Urgent Care, Dorchester"

PATIENT = {"email": "demousername@medvault-demo.test", "role": "patient",
           "display_name": "Frank Russo"}
CLINICIAN = {"email": "dr.nair@medvault-demo.test", "role": "clinician",
             "display_name": "Dr. Priya Nair",
             "npi_record": {"npi": "0000000000", "name": "PRIYA NAIR",
                            "specialty": "Family Medicine", "license": "DEMO",
                            "license_state": "MA"}}

PROFILE = {
    "full_name": "Frank Russo", "date_of_birth": "1955-04-09", "blood_type": "A+",
    "allergies": "Penicillin (hives)",
    "conditions": "Type 2 diabetes, high blood pressure, atrial fibrillation, "
                  "high cholesterol",
    "emergency_name": "Sarah Russo", "emergency_relation": "daughter",
    "emergency_phone": "+1 212 555 0123",
    "insurer": "Medicare + Medigap Plan G", "member_id": "DEMO-4471-FR",
    "gp_name": "Dr. Priya Nair", "gp_phone": "+1 617 555 0190",
    "organ_donor": "Yes",
    "notes": "Takes a blood thinner (apixaban): tell any doctor before a procedure. "
             "Reading glasses; lives alone in Dorchester, Boston.",
}


def _lab(name, value, unit, ref, flag, code, day):
    return {"name": name, "value": value, "unit": unit, "reference_range": ref,
            "flag": flag, "code": code, "taken_on": day}


def _panel(day, a1c=None, ldl=None, egfr=None, k=None, cr=None, glucose=None, na=None):
    """One blood panel. Flags are the lab's, printed beside the value - never ours."""
    rows = []
    if a1c:
        rows.append(_lab("Hemoglobin A1c", a1c, "%", "4.0-5.6",
                         "H" if float(a1c) > 5.6 else "", "4548-4", day))
    if glucose:
        rows.append(_lab("Glucose", glucose, "mg/dL", "70-99",
                         "H" if int(glucose) > 99 else "", "2345-7", day))
    if na:
        rows.append(_lab("Sodium", na, "mmol/L", "135-145", "", "2951-2", day))
    if k:
        rows.append(_lab("Potassium", k, "mmol/L", "3.5-5.1",
                         "H" if float(k) > 5.1 else "", "2823-3", day))
    if cr:
        rows.append(_lab("Creatinine", cr, "mg/dL", "0.7-1.2",
                         "H" if float(cr) > 1.2 else "", "2160-0", day))
    if egfr:
        rows.append(_lab("eGFR", egfr, "mL/min/1.73m2", ">=60",
                         "L" if int(egfr) < 60 else "", "98979-8", day))
    if ldl:
        rows.append(_lab("LDL cholesterol", ldl, "mg/dL", "<100",
                         "H" if int(ldl) >= 100 else "", "13457-7", day))
    return rows


RECORDS = [
    {"kind": "visit", "title": "Annual wellness visit", "date": "2025-11-04", "provider": GP,
     "verified": True,
     "summary": "Yearly check-up. Blood pressure 148/90. Type 2 diabetes and cholesterol "
                "above target; metformin and atorvastatin continued, lisinopril started. "
                "Follow up in 3 months.",
     "raw_text": "BACK BAY FAMILY PRACTICE - ANNUAL WELLNESS VISIT\nPatient: Frank Russo  "
                 "DOB 1955-04-09\nDate: 2025-11-04   Clinician: Dr. Priya Nair\n\nVitals: "
                 "BP 148/90, HR 76, weight 196 lb, BMI 28.9\nProblems: type 2 diabetes "
                 "(since 2019), hypertension, hyperlipidemia\nPlan: continue metformin "
                 "500 mg twice daily and atorvastatin 40 mg at bedtime. Start lisinopril "
                 "10 mg daily. Diet and walking 30 min/day. Labs today. Follow up in 3 months."},
    {"kind": "lab", "title": "Annual blood work", "date": "2025-11-04", "provider": GP,
     "verified": True, "summary": "HbA1c and LDL above target; kidney function normal.",
     "labs": _panel("2025-11-04", a1c="7.9", ldl="128", egfr="68", k="4.4", cr="1.1",
                    glucose="161", na="140")},
    {"kind": "lab", "title": "Diabetes check", "date": "2026-02-10", "provider": GP,
     "verified": True, "summary": "HbA1c a little lower than in November.",
     "labs": _panel("2026-02-10", a1c="7.6", egfr="66", k="4.5", cr="1.1")},
    {"kind": "visit", "title": "Emergency department visit", "date": "2026-03-14",
     "provider": ED,
     "summary": "Seen after a fall on icy steps while visiting family. Head CT and blood "
                "tests were normal apart from blood sugar; discharged the same day.",
     "raw_text": "HOSPITAL U - EMERGENCY DEPARTMENT NOTE\nPatient: Frank Russo  DOB "
                 "1955-04-09   Arrived 2026-03-14 11:42\nComplaint: fall on icy steps, "
                 "struck back of head, no loss of consciousness.\nExam: small scalp "
                 "bruise, neuro exam normal, no neck or back tenderness.\nTests: CT head "
                 "without contrast; CMP; CBC.\nResults: CT - no bleed or fracture. Glucose "
                 "182, otherwise unremarkable.\nDisposition: discharged 16:05 with "
                 "acetaminophen as needed. Return if headache worsens or vomiting."},
    {"kind": "imaging", "title": "CT head (no contrast)", "date": "2026-03-14", "provider": ED,
     "summary": "No bleeding or fracture seen.",
     "raw_text": "CT HEAD WITHOUT CONTRAST - 2026-03-14\nIndication: fall, head strike.\n"
                 "Findings: no intracranial hemorrhage, mass effect or skull fracture. "
                 "Age-appropriate volume loss.\nImpression: no acute finding."},
    {"kind": "lab", "title": "Comprehensive metabolic panel", "date": "2026-03-14",
     "provider": ED, "summary": "Blood sugar high; kidney and salts normal.",
     "labs": _panel("2026-03-14", glucose="182", na="139", k="4.6", cr="1.2", egfr="64")},
    {"kind": "lab", "title": "Complete blood count", "date": "2026-03-14", "provider": ED,
     "summary": "Blood counts normal.",
     "labs": [_lab("Hemoglobin", "13.9", "g/dL", "13.5-17.5", "", "718-7", "2026-03-14"),
              _lab("White blood cells", "7.2", "10^3/uL", "4.5-11.0", "", "6690-2", "2026-03-14"),
              _lab("Platelets", "231", "10^3/uL", "150-400", "", "777-3", "2026-03-14")]},
    {"kind": "prescription", "title": "ER discharge prescription", "date": "2026-03-14",
     "provider": ED, "summary": "Acetaminophen for pain after the fall.",
     "meds": [{"name": "Acetaminophen", "dose": "500 mg", "frequency": "every 6 hours as needed",
               "duration": "5 days", "reason": "Pain after the fall", "active": False}]},
    {"kind": "visit", "title": "Cardiology consult: atrial fibrillation", "date": "2026-04-02",
     "provider": CARDIO,
     "summary": "Palpitations; ECG showed atrial fibrillation. Started apixaban to lower "
                "stroke risk and metoprolol to slow the heart rate. Follow up in 3 months.",
     "raw_text": "BOSTON HEART ASSOCIATES - CONSULTATION\nPatient: Frank Russo   Date: "
                 "2026-04-02   Dr. Elena Park, Cardiology\nReason: palpitations for two "
                 "weeks.\nECG: atrial fibrillation, ventricular rate 104.\nCHA2DS2-VASc "
                 "score 3 (age, hypertension, diabetes).\nPlan: apixaban 5 mg twice daily; "
                 "metoprolol succinate 25 mg daily; echocardiogram. Follow up in 3 months."},
    {"kind": "prescription", "title": "Cardiology prescriptions", "date": "2026-04-02",
     "provider": CARDIO, "summary": "Apixaban and metoprolol for atrial fibrillation.",
     "meds": [{"name": "Apixaban", "dose": "1 tablet (5 mg)", "frequency": "twice daily",
               "reason": "Atrial fibrillation (stroke prevention)"},
              {"name": "Metoprolol succinate", "dose": "1 tablet (25 mg)",
               "frequency": "once daily", "reason": "Heart rate (atrial fibrillation)"}]},
    {"kind": "imaging", "title": "Echocardiogram", "date": "2026-04-20", "provider": CARDIO,
     "summary": "Heart pumping normally (ejection fraction 55%); left upper chamber mildly "
                "enlarged.",
     "raw_text": "TRANSTHORACIC ECHOCARDIOGRAM - 2026-04-20\nLV size and wall motion normal. "
                 "LVEF 55%. Left atrium mildly dilated. Valves without significant disease.\n"
                 "Impression: preserved systolic function; mild LA enlargement."},
    {"kind": "lab", "title": "Diabetes and cholesterol check", "date": "2026-06-15",
     "provider": GP, "verified": True, "summary": "HbA1c and LDL both improving.",
     "labs": _panel("2026-06-15", a1c="7.2", ldl="104", egfr="63", k="4.7", cr="1.2")},
    {"kind": "lab", "title": "Quarterly labs", "date": "2026-09-22", "provider": GP,
     "verified": True, "summary": "LDL now at target; HbA1c closer to goal.",
     "labs": _panel("2026-09-22", a1c="6.9", ldl="88", egfr="61", k="4.8", cr="1.2")},
    {"kind": "visit", "title": "Clinic visit: diabetes and blood pressure", "date": "2026-11-20",
     "provider": GP, "verified": True,
     "summary": "Blood pressure 142/88, still above goal: lisinopril raised to 20 mg. "
                "Repeat labs in 3 weeks to check kidney function and potassium.",
     "raw_text": "BACK BAY FAMILY PRACTICE - OFFICE VISIT\nDate: 2026-11-20   Dr. Priya Nair\n"
                 "BP 142/88 (home readings 138-146). HbA1c 6.9 in September.\nPlan: increase "
                 "lisinopril to 20 mg daily. Continue metformin, atorvastatin, apixaban, "
                 "metoprolol. Repeat labs in 3 weeks (BMP)."},
    {"kind": "prescription", "title": "Repeat prescriptions", "date": "2026-11-20",
     "provider": GP, "verified": True,
     "summary": "Metformin, lisinopril (new dose) and atorvastatin.",
     "meds": [{"name": "Metformin", "dose": "1 tablet (500 mg)", "frequency": "twice daily",
               "reason": "Type 2 diabetes"},
              {"name": "Lisinopril", "dose": "1 tablet (20 mg)", "frequency": "once daily",
               "reason": "High blood pressure"},
              {"name": "Atorvastatin", "dose": "1 tablet (40 mg)",
               "frequency": "once daily at bedtime", "reason": "High cholesterol"}]},
    {"kind": "visit", "title": "Urgent care: sinus infection", "date": "2026-12-10",
     "provider": URGENT,
     "summary": "Ten days of facial pain and congestion; treated as a bacterial sinus "
                "infection with a 10-day antibiotic course.",
     "raw_text": "CITYCARE URGENT CARE - VISIT NOTE\nDate: 2026-12-10\nComplaint: facial "
                 "pressure, congestion, 10 days.\nAssessment: acute bacterial sinusitis.\n"
                 "Plan: amoxicillin-clavulanate 875 mg twice daily for 10 days. Fluids."},
    {"kind": "prescription", "title": "Urgent care prescription", "date": "2026-12-10",
     "provider": URGENT, "summary": "An antibiotic for a sinus infection.",
     "meds": [{"name": "Amoxicillin-clavulanate", "dose": "1 tablet (875 mg)",
               "frequency": "twice daily", "duration": "10 days",
               "reason": "Sinus infection"}]},
    {"kind": "lab", "title": "Basic metabolic panel (repeat)", "date": "2026-12-15",
     "provider": GP,
     "summary": "Potassium above the lab's range and kidney function a little lower, after "
                "the lisinopril increase. Recheck potassium in 2 days.",
     "raw_text": "BACK BAY FAMILY PRACTICE - LAB RESULTS 2026-12-15\nOrdered after "
                 "lisinopril increase on 2026-11-20.\nPotassium 5.6 H (3.5-5.1). Creatinine "
                 "1.3 H. eGFR 56 L. Sodium 138. Glucose 148 H.\nNote: recheck potassium in "
                 "2 days.",
     "labs": _panel("2026-12-15", egfr="56", k="5.6", cr="1.3", glucose="148", na="138")},
]

# How much each box holds once the week's doses have come out of it, and what else the
# demo shows on the Medicines screen: metformin runs low, apixaban expires soon.
STOCK = {
    "Metformin": {"left": 6, "refill_size": 60},
    "Lisinopril": {"left": 24, "refill_size": 30},
    "Atorvastatin": {"left": 21, "refill_size": 30},
    "Apixaban": {"left": 40, "refill_size": 60, "expires": "2027-01-06"},
    "Metoprolol succinate": {"left": 25, "refill_size": 30},
    "Amoxicillin-clavulanate": {"left": 4, "refill_size": 20},
}

# Doses nobody tapped (the Guardian says "not marked") and one skipped, by days before the
# presentation and time of day. Everything else in the week is marked taken.
NOT_MARKED = {("Apixaban", 4, "20:00"), ("Apixaban", 2, "20:00"), ("Atorvastatin", 5, "22:00")}
SKIPPED = {("Metformin", 3, "08:00")}
# Left for the presenter to tap live on the day: the morning dose that is still open.
LEFT_FOR_LIVE = {("Metoprolol succinate", "08:00")}

BILL = "08_frank_er"
