import json
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from django.db.models import Q

from . import ai_chat
from .engine import analyze_note
from .models import SignUpRequest

User = get_user_model()

SAMPLE_PATIENTS = [
    {"id":"P-001","name":"Arjun Sharma","age":62,"priority":"RED","time":"08:14","symptoms":"Crushing chest pain, diaphoresis","clinician":"Dr. Mehta","status":"In treatment","summary":"Acute MI suspected. Crushing retrosternal pain for 25 min, radiating to left arm. Diaphoretic on arrival.","recommended_action":"Immediate cath lab activation — door-to-balloon target <90 min","risks":["ACS","STEMI","Cardiogenic shock"],"vitals":{"HR":{"value":"138","label":"Tachycardia"},"BP":{"value":"86/58","label":"Hypotension"},"SpO2":{"value":"89%","label":"Low"}},"differential":["STEMI","NSTEMI","Aortic dissection"]},
    {"id":"P-002","name":"Priya Nanda","age":34,"priority":"YELLOW","time":"08:41","symptoms":"Severe abdominal pain, fever 101.2°F","clinician":"Dr. Singh","status":"Awaiting labs","summary":"Possible appendicitis or pelvic pathology. Fever with right iliac fossa tenderness.","recommended_action":"Surgical consult + abdominal ultrasound","risks":["Appendicitis","Sepsis risk"],"vitals":{"HR":{"value":"102","label":"Mild tachycardia"},"Temp":{"value":"101.2°F","label":"Fever"},"SpO2":{"value":"97%","label":"Normal"}},"differential":["Appendicitis","Ovarian torsion","PID"]},
    {"id":"P-003","name":"Rajan Das","age":19,"priority":"GREEN","time":"09:05","symptoms":"Laceration left arm, stable","clinician":"Nurse Lakshmi","status":"Waiting","summary":"3cm laceration on left forearm, no neurovascular compromise, vitals normal.","recommended_action":"Wound irrigation and closure","risks":[],"vitals":{"HR":{"value":"78","label":"Normal"},"BP":{"value":"118/76","label":"Normal"},"SpO2":{"value":"99%","label":"Normal"}},"differential":["Simple laceration"]},
]

# ── Auth helpers ────────────────────────────────────────
def _auth_by_email_or_username(identifier, password):
    """Allow login with email, phone (stored in username), or username."""
    # Try username directly
    user = authenticate(username=identifier, password=password)
    if user:
        return user
    # Try by email
    try:
        u = User.objects.get(email__iexact=identifier)
        return authenticate(username=u.username, password=password)
    except User.DoesNotExist:
        pass
    return None

def login_view(request):
    if request.user.is_authenticated:
        return redirect("triage:landing")
    error = None
    if request.method == "POST":
        identifier = request.POST.get("identifier", "").strip()
        password   = request.POST.get("password", "")
        remember   = request.POST.get("remember_me")
        if not identifier or not password:
            error = "Please enter your email/username and password."
        else:
            user = _auth_by_email_or_username(identifier, password)
            if user and user.is_active:
                login(request, user)
                if not remember:
                    request.session.set_expiry(0)
                return redirect(request.POST.get("next") or "triage:landing")
            else:
                error = "Invalid credentials. Please check and try again."
    return render(request, "triage/login.html", {
        "error": error,
        "next": request.GET.get("next", ""),
        "tab": "login",
    })

def logout_view(request):
    logout(request)
    return redirect("triage:login")

def signup_view(request):
    error = None
    data = {}
    if request.method == "POST":
        data = request.POST
        full_name = data.get("full_name","").strip()
        email     = data.get("email","").strip()
        password  = data.get("su_password","").strip()
        role      = data.get("role","paramedic")
        unit      = data.get("unit","").strip()
        phone     = data.get("phone","").strip()

        if not full_name or not email or not password:
            error = "Full name, email and password are required."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif User.objects.filter(email__iexact=email).exists():
            error = "An account with this email already exists. Please sign in."
        else:
            # Create user immediately — no approval needed
            username = email.split("@")[0]
            # Make username unique if taken
            base, i = username, 1
            while User.objects.filter(username=username).exists():
                username = f"{base}{i}"; i += 1

            names = full_name.split(" ", 1)
            user = User.objects.create_user(
                username=username, email=email, password=password,
                first_name=names[0], last_name=names[1] if len(names)>1 else "",
            )
            # Also log the request in admin for record-keeping
            SignUpRequest.objects.get_or_create(email=email, defaults={
                "full_name": full_name, "role": role,
                "unit": unit, "phone": phone, "status": "approved",
            })
            # Log the user in straight away
            login(request, user)
            return redirect("triage:landing")

    return render(request, "triage/login.html", {
        "tab": "signup", "signup_error": error, "signup_data": data,
    })

# ── Protected pages ─────────────────────────────────────
@login_required
def landing(request):
    return render(request, "triage/landing.html")

@login_required
def dashboard(request):
    counts = {k: sum(p["priority"]==k.upper() for p in SAMPLE_PATIENTS) for k in ("red","yellow","green")}
    return render(request, "triage/dashboard.html", {"patients": SAMPLE_PATIENTS, "counts": counts})

@login_required
def patients(request):
    return render(request, "triage/patients.html", {"patients": SAMPLE_PATIENTS})

@login_required
def new_session(request):
    return render(request, "triage/new_session.html")

@login_required
def patient_summary(request, patient_id):
    patient = next((p for p in SAMPLE_PATIENTS if p["id"]==patient_id), SAMPLE_PATIENTS[0])
    return render(request, "triage/summary.html", {"patient": patient})

@login_required
@require_POST
def analyze(request):
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    note = (payload.get("note") or "").strip()
    if not note:
        return JsonResponse({"error": "Please enter a patient note."}, status=400)
    return JsonResponse(analyze_note(note))

@login_required
@require_POST
def chat(request):
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Malformed request."}, status=400)
    history = [
        {"role": t.get("role"), "content": t.get("content","")}
        for t in (payload.get("history") or [])
        if t.get("role") in ("user","assistant") and t.get("content","").strip()
    ][-20:]
    if not history or history[-1]["role"] != "user":
        return JsonResponse({"error": "No message to send."}, status=400)
    try:
        reply = ai_chat.send_chat_message(history)
    except Exception as exc:
        reply = f"⚠ Could not reach AI: {str(exc)[:100]}"
    return JsonResponse({"reply": reply})
