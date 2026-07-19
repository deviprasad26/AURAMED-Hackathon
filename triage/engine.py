import re
from dataclasses import dataclass


RED_FLAGS = {
    "chest pain": 28,
    "stroke": 30,
    "unconscious": 35,
    "seizure": 30,
    "severe bleeding": 32,
    "difficulty breathing": 30,
    "shortness of breath": 28,
    "anaphylaxis": 35,
    "trauma": 24,
    "burn": 20,
    "pregnant": 12,
}

SYMPTOMS = [
    "fever",
    "cough",
    "chest pain",
    "shortness of breath",
    "difficulty breathing",
    "dizziness",
    "vomiting",
    "headache",
    "abdominal pain",
    "bleeding",
    "confusion",
    "weakness",
    "rash",
    "burn",
    "trauma",
    "seizure",
    "stroke",
]


@dataclass
class VitalResult:
    value: str
    score: int
    label: str


def _find(pattern, text, flags=re.I):
    match = re.search(pattern, text, flags)
    return match.group(1) if match else None


def _score_spo2(value):
    if value < 90:
        return VitalResult(f"{value}%", 32, "critically low")
    if value < 94:
        return VitalResult(f"{value}%", 18, "low")
    return VitalResult(f"{value}%", 0, "normal")


def _score_hr(value):
    if value >= 130 or value <= 45:
        return VitalResult(f"{value} bpm", 20, "critical")
    if value >= 110 or value <= 55:
        return VitalResult(f"{value} bpm", 10, "concerning")
    return VitalResult(f"{value} bpm", 0, "normal")


def _score_temp(value):
    if value >= 103 or value <= 95:
        return VitalResult(f"{value:g} F", 16, "critical")
    if value >= 100.4:
        return VitalResult(f"{value:g} F", 8, "fever")
    return VitalResult(f"{value:g} F", 0, "normal")


def _score_bp(sys_value, dia_value):
    if sys_value < 90 or dia_value < 60:
        return VitalResult(f"{sys_value}/{dia_value}", 24, "hypotensive")
    if sys_value >= 180 or dia_value >= 120:
        return VitalResult(f"{sys_value}/{dia_value}", 18, "hypertensive crisis")
    if sys_value >= 140 or dia_value >= 90:
        return VitalResult(f"{sys_value}/{dia_value}", 8, "elevated")
    return VitalResult(f"{sys_value}/{dia_value}", 0, "normal")


def analyze_note(note):
    text = " ".join(note.lower().split())
    score = 0
    matched_risks = []

    for phrase, points in RED_FLAGS.items():
        if phrase in text:
            score += points
            matched_risks.append(phrase.title())

    age = _find(r"\b(?:age|aged)?\s*(\d{1,3})\s*(?:yo|y/o|year|years|m|f)?\b", text)
    if age:
        age_int = int(age)
        if age_int >= 70:
            score += 10
            matched_risks.append("Older adult")
        elif age_int <= 5:
            score += 8
            matched_risks.append("Pediatric patient")

    vitals = {}
    spo2 = _find(r"(?:spo2|o2|oxygen(?: sat(?:uration)?)?)\s*[:\-]?\s*(\d{2,3})\s*%?", text)
    if spo2:
        result = _score_spo2(int(spo2))
        vitals["SpO2"] = result
        score += result.score

    hr = _find(r"(?:hr|heart rate|pulse)\s*[:\-]?\s*(\d{2,3})", text)
    if hr:
        result = _score_hr(int(hr))
        vitals["Heart rate"] = result
        score += result.score

    temp = _find(r"(?:temp|temperature|fever)\s*[:\-]?\s*(\d{2,3}(?:\.\d+)?)", text)
    if temp:
        value = float(temp)
        if value < 45:
            value = value * 9 / 5 + 32
        result = _score_temp(value)
        vitals["Temperature"] = result
        score += result.score

    bp = re.search(r"(?:bp|blood pressure)?\s*[:\-]?\s*(\d{2,3})\s*/\s*(\d{2,3})", text)
    if bp:
        result = _score_bp(int(bp.group(1)), int(bp.group(2)))
        vitals["Blood pressure"] = result
        score += result.score

    extracted_symptoms = [symptom.title() for symptom in SYMPTOMS if symptom in text]
    if "pain 9" in text or "pain 10" in text or "severe pain" in text:
        score += 10
        matched_risks.append("Severe pain")

    if score >= 55:
        priority = "RED"
        action = "Immediate physician review and resuscitation bay preparation."
    elif score >= 25:
        priority = "YELLOW"
        action = "Clinician review within 15 minutes and repeat vitals."
    else:
        priority = "GREEN"
        action = "Routine triage queue with safety-net monitoring."

    differential = []
    if "chest pain" in text or "shortness of breath" in text:
        differential.extend(["Acute coronary syndrome", "Pulmonary embolism", "Respiratory distress"])
    if "fever" in text or "cough" in text:
        differential.extend(["Respiratory infection", "Sepsis screen", "Viral syndrome"])
    if "stroke" in text or "weakness" in text or "confusion" in text:
        differential.extend(["Stroke pathway", "Hypoglycemia", "Altered mental status"])
    if not differential:
        differential = ["Focused clinical assessment required", "Monitor for deterioration"]

    return {
        "priority": priority,
        "score": min(score, 100),
        "risks": matched_risks[:6],
        "symptoms": extracted_symptoms[:8],
        "vitals": {name: result.__dict__ for name, result in vitals.items()},
        "recommended_action": action,
        "differential": differential[:4],
        "summary": build_summary(note, extracted_symptoms, vitals, priority),
    }


def build_summary(note, symptoms, vitals, priority):
    symptom_text = ", ".join(symptoms[:4]) if symptoms else "unstructured symptoms"
    vital_text = ", ".join(f"{name} {value.value}" for name, value in vitals.items()) or "no vitals captured"
    return f"{priority} priority patient with {symptom_text}. Captured vitals: {vital_text}. Source note: {note[:180]}"
