# AgriGuardian AI

AgriGuardian AI - Agriculture & Environment Intelligence Platform is a Streamlit hackathon app for crop disease detection, soil guidance, weather intelligence, AI farming chat, sustainability scoring, PDF reports, voice output, and SQLite history tracking.

## Features

- Dashboard with farmer profile, KPI cards, trend charts, and risk warnings
- Crop Doctor image upload with Gemini Vision support and realistic demo fallback
- Dynamic crop identification, disease detection, severity, confidence, treatment, fertilizers, pesticides, prevention, and recovery estimate
- Soil Health Advisor with radar chart, score, deficiencies, and yield prediction
- Weather Intelligence using OpenWeatherMap with dummy fallback data
- Context-aware Gemini farming assistant in English, Hindi, and Telugu using crop, soil, weather, and sustainability data
- Sustainability score gauge and improvement suggestions
- Voice Assistant with "Explain My Farm" and "Explain Entire Application" narration, audio player, and MP3 download
- PDF report generation using ReportLab
- SQLite history for image analyses, chat, reports, and weather searches
- Dark/light mode, language settings, voice toggle, and notification toggle
- Login page with agriculture-themed glass UI and animated shining headings

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Optional API Keys

The app works without API keys by using realistic demo data. To enable live AI and weather:

```bash
set GEMINI_API_KEY=your_gemini_key
set OPENWEATHERMAP_API_KEY=your_openweathermap_key
streamlit run app.py
```

You can also paste keys inside the Settings page for the current session.

## Login

Use any username and password. This keeps the demo simple for contest judging.

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── README.md
└── agriguardian_history.db   # created automatically after first run
```

## Notes

- Raw API errors are hidden from users.
- If Gemini or OpenWeatherMap is unavailable, the app automatically returns realistic dynamic agriculture demo results.
- Expert advice warnings are shown wherever severe crop risk or pesticide decisions may occur.
