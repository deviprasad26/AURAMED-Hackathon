# AuraMed AI Hackathon Project

AuraMed AI is a lightweight emergency triage assistant built with Django. It converts unstructured frontline notes into a structured clinical summary, triage priority, risk signals, vitals, and recommended action.

## What is included

- Django backend with a `/api/analyze/` triage endpoint
- Responsive dashboard based on the Google Stitch UI direction
- Single-input triage workflow for field notes or transcripts
- Patient summary screen with extracted clinical details
- Offline rule-based scoring so the demo works without an API key

## Run locally

```powershell
cd auramed_hackathon_complete
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Optional API upgrade

The current version is intentionally offline and demo-safe. For a production version, add an LLM service behind `triage/engine.py` and keep the same output shape used by `/api/analyze/`.

## Suggested demo script

1. Open the dashboard and show the red/yellow/green queue.
2. Click `New Triage`.
3. Use the sample note or paste your own emergency note.
4. Click `Analyze Triage`.
5. Explain that the backend extracts vitals and flags risk signals before assigning priority.
