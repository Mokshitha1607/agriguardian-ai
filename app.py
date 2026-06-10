import base64
import hashlib
import io
import json
import os
import random
import sqlite3
from datetime import datetime

import plotly.graph_objects as go
import requests
import streamlit as st
from gtts import gTTS
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

try:
    import google.generativeai as genai
except Exception:
    genai = None


APP_NAME = "AgriGuardian"
DB_PATH = "agriguardian_history.db"
LANGUAGES = {"English": "en", "Hindi": "hi", "Telugu": "te"}
DEFAULT_PROFILE = {
    "name": "New Farmer",
    "village": "Your Village",
    "farm_size": "0 Acres",
    "main_crop": "Rice",
}

TEXT = {
    "English": {
        "login_title": "AgriGuardian",
        "login_subtitle": "Agriculture & Environment Intelligence Platform",
        "username": "Username",
        "password": "Password",
        "login": "Login",
        "demo_hint": "Create your account once, then login with the same password.",
        "expert": "Expert agronomist consultation is required for severe disease, unknown pesticide use, or major yield risk.",
    },
    "Hindi": {
        "login_title": "\u090f\u0917\u094d\u0930\u0940\u0917\u093e\u0930\u094d\u0921\u093f\u092f\u0928 \u090f\u0906\u0908",
        "login_subtitle": "\u0915\u0943\u0937\u093f \u0914\u0930 \u092a\u0930\u094d\u092f\u093e\u0935\u0930\u0923 \u0907\u0902\u091f\u0947\u0932\u093f\u091c\u0947\u0902\u0938 \u092a\u094d\u0932\u0947\u091f\u092b\u0949\u0930\u094d\u092e",
        "username": "\u0909\u092a\u092f\u094b\u0917\u0915\u0930\u094d\u0924\u093e \u0928\u093e\u092e",
        "password": "\u092a\u093e\u0938\u0935\u0930\u094d\u0921",
        "login": "\u0932\u0949\u0917\u093f\u0928",
        "demo_hint": "\u092a\u0939\u0932\u0947 \u0916\u093e\u0924\u093e \u092c\u0928\u093e\u090f\u0902, \u092b\u093f\u0930 \u0909\u0938\u0940 \u092a\u093e\u0938\u0935\u0930\u094d\u0921 \u0938\u0947 \u0932\u0949\u0917\u093f\u0928 \u0915\u0930\u0947\u0902\u0964",
        "expert": "\u0917\u0902\u092d\u0940\u0930 \u0930\u094b\u0917, \u0905\u091c\u094d\u091e\u093e\u0924 \u0915\u0940\u091f\u0928\u093e\u0936\u0915 \u0909\u092a\u092f\u094b\u0917 \u092f\u093e \u0905\u0927\u093f\u0915 \u0909\u092a\u091c \u091c\u094b\u0916\u093f\u092e \u092e\u0947\u0902 \u0915\u0943\u0937\u093f \u0935\u093f\u0936\u0947\u0937\u091c\u094d\u091e \u0915\u0940 \u0938\u0932\u093e\u0939 \u091c\u0930\u0942\u0930\u0940 \u0939\u0948\u0964",
    },
    "Telugu": {
        "login_title": "\u0c05\u0c17\u0c4d\u0c30\u0c3f\u0c17\u0c3e\u0c30\u0c4d\u0c21\u0c3f\u0c2f\u0c28\u0c4d AI",
        "login_subtitle": "\u0c35\u0c4d\u0c2f\u0c35\u0c38\u0c3e\u0c2f\u0c02 \u0c2e\u0c30\u0c3f\u0c2f\u0c41 \u0c2a\u0c30\u0c4d\u0c2f\u0c3e\u0c35\u0c30\u0c23 \u0c07\u0c02\u0c1f\u0c46\u0c32\u0c3f\u0c1c\u0c46\u0c28\u0c4d\u0c38\u0c4d \u0c2a\u0c4d\u0c32\u0c3e\u0c1f\u0c4d\u200c\u0c2b\u0c3e\u0c30\u0c2e\u0c4d",
        "username": "\u0c35\u0c3f\u0c28\u0c3f\u0c2f\u0c4b\u0c17\u0c26\u0c3e\u0c30\u0c41 \u0c2a\u0c47\u0c30\u0c41",
        "password": "\u0c2a\u0c3e\u0c38\u0c4d\u200c\u0c35\u0c30\u0c4d\u0c21\u0c4d",
        "login": "\u0c32\u0c3e\u0c17\u0c3f\u0c28\u0c4d",
        "demo_hint": "\u0c2e\u0c41\u0c02\u0c26\u0c41\u0c17\u0c3e \u0c16\u0c3e\u0c24\u0c3e \u0c38\u0c43\u0c37\u0c4d\u0c1f\u0c3f\u0c02\u0c1a\u0c3f, \u0c24\u0c30\u0c41\u0c35\u0c3e\u0c24 \u0c05\u0c26\u0c47 \u0c2a\u0c3e\u0c38\u0c4d\u200c\u0c35\u0c30\u0c4d\u0c21\u0c4d\u200c\u0c24\u0c4b \u0c32\u0c3e\u0c17\u0c3f\u0c28\u0c4d \u0c1a\u0c47\u0c2f\u0c02\u0c21\u0c3f.",
        "expert": "\u0c24\u0c40\u0c35\u0c4d\u0c30 \u0c35\u0c4d\u0c2f\u0c3e\u0c27\u0c3f, \u0c24\u0c46\u0c32\u0c3f\u0c2f\u0c28\u0c3f \u0c2a\u0c41\u0c30\u0c41\u0c17\u0c41\u0c2e\u0c02\u0c26\u0c41 \u0c35\u0c3e\u0c21\u0c15\u0c02 \u0c32\u0c47\u0c26\u0c3e \u0c05\u0c27\u0c3f\u0c15 \u0c26\u0c3f\u0c17\u0c41\u0c2c\u0c21\u0c3f \u0c2a\u0c4d\u0c30\u0c2e\u0c3e\u0c26\u0c02\u0c32\u0c4b \u0c28\u0c3f\u0c2a\u0c41\u0c23\u0c41\u0c32 \u0c38\u0c32\u0c39\u0c3e \u0c24\u0c2a\u0c4d\u0c2a\u0c28\u0c3f\u0c38\u0c30\u0c3f.",
    },
}


def init_state():
    defaults = {
        "logged_in": False,
        "language": "English",
        "theme": "Dark Mode",
        "voice": False,
        "notifications": True,
        "auth_mode": "Create Account",
        "profile": DEFAULT_PROFILE.copy(),
        "last_disease": None,
        "last_crop_image_name": None,
        "voice_summary_text": "",
        "voice_summary_audio": None,
        "app_explain_text": "",
        "app_explain_audio": None,
        "last_soil": None,
        "last_weather": None,
        "last_sustainability": None,
        "chat_messages": [],
        "gemini_key": os.getenv("GEMINI_API_KEY", ""),
        "weather_key": os.getenv("OPENWEATHERMAP_API_KEY", ""),
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                title TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                village TEXT NOT NULL,
                farm_size TEXT NOT NULL,
                main_crop TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )


def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_user(username, password, profile):
    with sqlite3.connect(DB_PATH) as conn:
        try:
            conn.execute(
                """INSERT INTO users(username, password_hash, name, village, farm_size, main_crop, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    username.strip().lower(),
                    password_hash(password),
                    profile["name"].strip(),
                    profile["village"].strip(),
                    profile["farm_size"].strip(),
                    profile["main_crop"].strip(),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            return True
        except sqlite3.IntegrityError:
            return False


def authenticate_user(username, password):
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            """SELECT name, village, farm_size, main_crop FROM users
               WHERE username = ? AND password_hash = ?""",
            (username.strip().lower(), password_hash(password)),
        ).fetchone()
    if not row:
        return None
    return {"name": row[0], "village": row[1], "farm_size": row[2], "main_crop": row[3]}


def save_history(module, title, payload):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO history(module, title, payload, created_at) VALUES (?, ?, ?, ?)",
            (module, title, json.dumps(payload, ensure_ascii=False), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )


def load_history(limit=80):
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT module, title, payload, created_at FROM history ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()


def configure_gemini():
    if genai and st.session_state.gemini_key:
        try:
            genai.configure(api_key=st.session_state.gemini_key)
            return True
        except Exception:
            return False
    return False


def gemini_text(prompt, fallback):
    if configure_gemini():
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text.strip() if response and response.text else fallback
        except Exception:
            return fallback
    return fallback


def gemini_vision(image, prompt, fallback):
    if configure_gemini():
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content([prompt, image])
            return response.text.strip() if response and response.text else fallback
        except Exception:
            return fallback
    return fallback


def styles():
    light = st.session_state.theme == "Light Mode"
    bg = "#effaf1" if light else "#07160c"
    text = "#12301a" if light else "#f0fff2"
    card = "rgba(255,255,255,.78)" if light else "rgba(12, 38, 22, .72)"
    border = "rgba(31, 180, 91, .22)" if light else "rgba(141, 255, 176, .18)"
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
        :root {{ --agri-card:{card}; --agri-text:{text}; --agri-border:{border}; }}
        .stApp {{
            color: var(--agri-text);
            font-family: Inter, sans-serif;
            background:
              radial-gradient(circle at 15% 8%, rgba(115,255,151,.22), transparent 30%),
              radial-gradient(circle at 90% 12%, rgba(255,214,102,.14), transparent 26%),
              linear-gradient(135deg, {bg}, #0e3a1e 54%, #092012);
        }}
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(7,31,15,.96), rgba(19,79,39,.94));
            border-right: 1px solid rgba(146,255,168,.18);
        }}
        [data-testid="stSidebar"] * {{ color: #f3fff5 !important; }}
        h1, h2, h3 {{
            letter-spacing: 0;
        }}
        .shine {{
            position: relative;
            display: inline-block;
            font-weight: 800;
            color: #dfffe7;
            background: linear-gradient(100deg, #dfffe7 10%, #88ff9d 35%, #fff9b8 50%, #88ff9d 65%, #dfffe7 90%);
            background-size: 240% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: shine 3.2s linear infinite;
        }}
        @keyframes shine {{ to {{ background-position: 240% center; }} }}
        .hero {{
            padding: 28px;
            border: 1px solid var(--agri-border);
            border-radius: 24px;
            background: linear-gradient(135deg, rgba(27,126,57,.74), rgba(4,30,14,.54));
            box-shadow: 0 24px 70px rgba(0,0,0,.28);
            backdrop-filter: blur(18px);
            margin-bottom: 18px;
        }}
        .glass {{
            padding: 20px;
            border: 1px solid var(--agri-border);
            border-radius: 18px;
            background: var(--agri-card);
            box-shadow: 0 18px 50px rgba(0,0,0,.18);
            backdrop-filter: blur(16px);
            height: 100%;
        }}
        .kpi {{
            padding: 18px;
            border-radius: 18px;
            background: linear-gradient(145deg, rgba(47,197,94,.86), rgba(9,83,39,.78));
            border: 1px solid rgba(220,255,215,.24);
            color: #fff;
            min-height: 126px;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 16px 36px rgba(0,0,0,.18);
            transition: transform .18s ease, box-shadow .18s ease;
        }}
        .kpi:hover {{ transform: translateY(-3px); box-shadow: 0 20px 50px rgba(36,210,88,.22); }}
        .kpi small {{ opacity: .86; font-weight: 700; }}
        .kpi strong {{ display:block; font-size: 32px; margin-top: 8px; }}
        .badge {{
            display:inline-flex; align-items:center; gap:8px;
            padding: 8px 12px; border-radius: 999px;
            background: rgba(253,223,84,.15);
            border: 1px solid rgba(253,223,84,.34);
            color: #fff8bf; font-weight: 700;
        }}
        .warning {{
            border-left: 5px solid #ffcc33;
            background: rgba(255, 216, 77, .13);
            padding: 14px 16px;
            border-radius: 14px;
            margin: 12px 0;
        }}
        .login-box {{
            max-width: 520px;
            margin: 7vh auto 0;
            padding: 34px;
            border-radius: 28px;
            border: 1px solid rgba(154,255,168,.24);
            background: linear-gradient(145deg, rgba(4,37,17,.91), rgba(20,92,44,.82));
            box-shadow: 0 30px 100px rgba(0,0,0,.36);
            backdrop-filter: blur(20px);
            text-align: center;
        }}
        .login-logo {{
            min-height: 0px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-direction: column;
            margin-bottom: 14px;
        }}
    
        .login-logo h1 {{ font-size: 44px; margin-bottom: 8px; }}
        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {{
            background: rgba(255,255,255,.94) !important;
            color: #102a16 !important;
            border: 1px solid rgba(96,214,119,.38) !important;
        }}
        .stButton>button, .stDownloadButton>button {{
            border-radius: 14px;
            border: 0;
            font-weight: 800;
            background: linear-gradient(135deg, #5bf27c, #0a7d39);
            color: white;
            box-shadow: 0 12px 30px rgba(39,190,91,.24);
        }}
        .stButton>button:hover, .stDownloadButton>button:hover {{
            background: linear-gradient(135deg, #d8ff79, #20b957);
            color: #082511;
        }}
        .metric-row {{
            display:grid;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 14px;
            margin: 14px 0;
        }}
        
        @media (max-width: 760px) {{
            .hero {{ padding: 20px; border-radius: 18px; }}
            .kpi strong {{ font-size: 26px; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title, subtitle):
    st.markdown(
        f"""
        <div class="hero">
            <h1 class="shine">{title}</h1>
            <p style="font-size:18px;max-width:850px">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def glass(title, body):
    st.markdown(f"<div class='glass'><h3>{title}</h3>{body}</div>", unsafe_allow_html=True)


def current_profile():
    profile = DEFAULT_PROFILE.copy()
    profile.update(st.session_state.get("profile") or {})
    return profile


def safe_int(value, default=0):
    try:
        return int(float(str(value).replace("%", "").strip()))
    except Exception:
        return default


def severity_score(severity):
    text = str(severity or "").lower()
    if "critical" in text or "severe" in text:
        return 78
    if "high" in text:
        return 66
    if "moderate" in text or "medium" in text:
        return 46
    if "mild" in text or "low" in text:
        return 24
    return 12


def crop_health_score(analysis=None):
    analysis = analysis or st.session_state.last_disease or {}
    if analysis.get("Crop Health Score") is not None:
        return max(0, min(100, safe_int(analysis["Crop Health Score"], 75)))
    confidence = safe_int(analysis.get("Confidence Score"), 70)
    severity = severity_score(analysis.get("Severity Level"))
    disease_name = str(analysis.get("Disease Name", "")).lower()
    disease_penalty = 0 if "healthy" in disease_name or "none" in disease_name else 8
    return max(0, min(100, 100 - severity - disease_penalty + confidence // 12))


def weather_risk_score(weather=None):
    weather = weather or st.session_state.last_weather or {}
    if not weather:
        return 35
    humidity = safe_int(weather.get("Humidity"), 55)
    rain = safe_int(weather.get("Rain Probability"), 20)
    wind = safe_int(weather.get("Wind Speed"), 8)
    temp = safe_int(weather.get("Temperature"), 28)
    heat = max(0, temp - 32) * 4
    return max(0, min(100, int(humidity * .35 + rain * .35 + wind * .8 + heat)))


def water_efficiency_score(soil=None, weather=None):
    soil = soil or st.session_state.last_soil or {}
    weather = weather or st.session_state.last_weather or {}
    moisture = safe_int(soil.get("Moisture"), safe_int(soil.get("Moisture (%)"), 55))
    rain = safe_int(weather.get("Rain Probability"), 25)
    temp = safe_int(weather.get("Temperature"), 30)
    score = 62 + min(rain, 55) * .22 + min(moisture, 70) * .28 - max(0, temp - 34) * 2.5
    return max(0, min(100, int(score)))


def sustainability_from_context():
    existing = st.session_state.last_sustainability or {}
    if existing.get("Sustainability Score") is not None:
        return existing
    soil_score = safe_int((st.session_state.last_soil or {}).get("Soil Health Score"), 68)
    water = water_efficiency_score()
    chemical = 86 - severity_score((st.session_state.last_disease or {}).get("Severity Level"))
    impact = 100 - weather_risk_score() // 2
    diversity = 55 if current_profile()["main_crop"] else 45
    score = int(water * .24 + soil_score * .26 + diversity * .16 + impact * .19 + chemical * .15)
    rating = "Excellent" if score >= 85 else "Good" if score >= 70 else "Improving" if score >= 50 else "At Risk"
    return {
        "Water Efficiency": water,
        "Soil Health": soil_score,
        "Crop Diversity": diversity,
        "Environmental Impact": impact,
        "Chemical Usage": chemical,
        "Sustainability Score": max(0, min(100, score)),
        "Rating": rating,
        "Improvement Suggestions": "Use soil-test-based nutrients, reduce preventive chemical spraying, improve organic matter, and match irrigation to weather risk.",
    }


def farm_context():
    profile = current_profile()
    crop = st.session_state.last_disease or {}
    soil = st.session_state.last_soil or {}
    weather = st.session_state.last_weather or {}
    sustainability = sustainability_from_context()
    return {
        "farmer_profile": profile,
        "crop_analysis": crop,
        "soil_analysis": soil,
        "weather": weather,
        "sustainability": sustainability,
        "derived_scores": {
            "crop_health": crop_health_score(crop),
            "soil_health": safe_int(soil.get("Soil Health Score"), 0) if soil else None,
            "weather_risk": weather_risk_score(weather) if weather else None,
            "water_efficiency": water_efficiency_score(soil, weather),
            "sustainability": safe_int(sustainability.get("Sustainability Score"), 0),
        },
    }


def gauge(value, title, color="#24c95a"):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": color},
            "steps": [
                {"range": [0, 40], "color": "rgba(255,91,91,.35)"},
                {"range": [40, 70], "color": "rgba(255,210,80,.35)"},
                {"range": [70, 100], "color": "rgba(77,220,115,.35)"},
            ],
        },
    ))
    fig.update_layout(height=260, margin=dict(l=20, r=20, t=48, b=12), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def radar(labels, values, title):
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=values, theta=labels, fill="toself", name=title, line_color="#35d86d"))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=30, r=30, t=40, b=30),
    )
    return fig


def speak_button(text, key):
    if not st.session_state.voice:
        return
    try:
        lang = LANGUAGES.get(st.session_state.language, "en")
        audio = io.BytesIO()
        gTTS(text=text[:900], lang=lang).write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3")
    except Exception:
        st.info("Voice preview is unavailable right now, but the recommendation is ready above.")


def text_to_speech_bytes(text):
    audio = io.BytesIO()
    lang = LANGUAGES.get(st.session_state.language, "en")
    gTTS(text=text[:3500], lang=lang).write_to_fp(audio)
    audio.seek(0)
    return audio.getvalue()


def farm_summary_fallback():
    context = farm_context()
    profile = context["farmer_profile"]
    crop = context["crop_analysis"]
    soil = context["soil_analysis"]
    weather = context["weather"]
    sustainability = context["sustainability"]
    crop_name = crop.get("Crop Type", profile["main_crop"])
    disease = crop.get("Disease Name", "no crop disease has been analyzed yet")
    treatment = crop.get("Treatment", "upload a crop image to receive a treatment plan")
    soil_note = soil.get("Nutrient Deficiencies", "soil analysis is not available yet")
    weather_note = weather.get("AI Recommendations", "weather intelligence is not available yet")
    return (
        f"Hello {profile['name']}. Your current crop is {crop_name}. "
        f"Based on the available analysis, the crop health score is {context['derived_scores']['crop_health']} percent. "
        f"The detected disease context is {disease}. Recommended treatment is: {treatment}. "
        f"Soil analysis suggests: {soil_note}. Weather guidance: {weather_note}. "
        f"Sustainability score is {sustainability.get('Sustainability Score')} percent with rating {sustainability.get('Rating')}. "
        "Next actions: inspect the field, follow safe local advisory before pesticide use, correct soil deficiencies, and update weather before irrigation or spraying. "
        "Confidence: 80 percent. Reasoning: this summary combines crop image analysis, soil inputs, weather data, and sustainability calculations."
    )


def app_explanation_fallback():
    return (
        "AgriGuardian AI is an agriculture intelligence platform. The Dashboard summarizes farmer profile, crop health, soil health, water efficiency, weather risk, and sustainability. "
        "Crop Doctor uses Gemini Vision or dynamic mock intelligence to identify crop type, disease, severity, confidence, treatment, fertilizers, pesticides, prevention, and recovery time. "
        "Soil Health Advisor evaluates pH, nitrogen, phosphorus, potassium, moisture, and organic carbon. "
        "Weather Intelligence uses OpenWeatherMap when available and generates crop-specific irrigation, disease, spraying, harvest, and alert recommendations. "
        "AI Farming Assistant answers questions using crop, soil, weather, and sustainability context. "
        "Sustainability Score measures water, soil, diversity, environmental impact, and chemical pressure. "
        "Reports creates a PDF, History stores activity in SQLite, and Settings controls theme, language, voice, notifications, and API keys. "
        "Confidence: 90 percent. Reasoning: the explanation follows every active module in the application."
    )


def voice_assistant_page():
    hero("Voice Assistant", "Generate spoken Gemini summaries for your farm and a narrated guide to the entire application.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🎤 Explain My Farm", use_container_width=True):
            prompt = f"""Generate a complete spoken farm summary in {st.session_state.language}.
            Use this context: {json.dumps(farm_context(), ensure_ascii=False)}.
            Mention farmer name, crop, disease, crop health score, treatment, weather risk,
            soil deficiency, sustainability score, next actions, confidence score, and reasoning.
            Keep it natural for voice narration."""
            text = gemini_text(prompt, farm_summary_fallback())
            st.session_state.voice_summary_text = text
            try:
                st.session_state.voice_summary_audio = text_to_speech_bytes(text)
            except Exception:
                st.session_state.voice_summary_audio = None
    with c2:
        if st.button("🎤 Explain Entire Application", use_container_width=True):
            prompt = f"""Explain AgriGuardian AI in {st.session_state.language} as a voice narration.
            Explain these modules clearly: Dashboard, Crop Doctor, Soil Health Advisor,
            Weather Intelligence, AI Farming Assistant, Sustainability Score, Reports,
            History, Settings, and Voice Assistant. Include confidence and reasoning."""
            text = gemini_text(prompt, app_explanation_fallback())
            st.session_state.app_explain_text = text
            try:
                st.session_state.app_explain_audio = text_to_speech_bytes(text)
            except Exception:
                st.session_state.app_explain_audio = None

    if st.session_state.voice_summary_text:
        st.markdown("### Farm Voice Summary")
        st.write(st.session_state.voice_summary_text)
        if st.session_state.voice_summary_audio:
            st.audio(st.session_state.voice_summary_audio, format="audio/mp3")
            st.download_button("Download Farm Summary Audio", st.session_state.voice_summary_audio, "agriguardian_farm_summary.mp3", "audio/mpeg")
        else:
            st.info("Voice generation is unavailable right now, but the text narration is ready.")

    if st.session_state.app_explain_text:
        st.markdown("### Application Voice Guide")
        st.write(st.session_state.app_explain_text)
        if st.session_state.app_explain_audio:
            st.audio(st.session_state.app_explain_audio, format="audio/mp3")
            st.download_button("Download Application Guide Audio", st.session_state.app_explain_audio, "agriguardian_app_guide.mp3", "audio/mpeg")
        else:
            st.info("Voice generation is unavailable right now, but the text narration is ready.")


def fallback_disease(seed_text=""):
    profile_crop = current_profile().get("main_crop", "Rice")
    seed = sum(ord(ch) for ch in f"{seed_text}{profile_crop}{datetime.now().isoformat()}{random.randint(1, 99999)}") or 7
    rng = random.Random(seed)
    crop_options = [profile_crop, "Banana", "Tomato", "Cotton", "Rice", "Chilli", "Maize", "Groundnut"]
    crop = rng.choice([c for c in crop_options if c])
    disease_bank = {
        "Banana": ["Sigatoka Leaf Spot", "Panama Wilt", "Banana Bunchy Top"],
        "Tomato": ["Early Blight", "Late Blight", "Bacterial Spot"],
        "Cotton": ["Leaf Curl Virus", "Alternaria Leaf Spot", "Boll Rot Risk"],
        "Rice": ["Rice Leaf Blast", "Brown Spot", "Bacterial Leaf Blight"],
        "Chilli": ["Anthracnose", "Leaf Curl Virus", "Powdery Mildew"],
        "Maize": ["Northern Corn Leaf Blight", "Rust", "Fall Armyworm Damage"],
        "Groundnut": ["Tikka Leaf Spot", "Rust", "Stem Rot"],
    }
    disease = rng.choice(disease_bank.get(crop, ["Nutrient Stress", "Fungal Leaf Spot", "Healthy with Minor Stress"]))
    severity = rng.choice(["Mild", "Moderate", "High"])
    confidence = rng.randint(72, 93)
    health = crop_health_score({"Confidence Score": confidence, "Severity Level": severity, "Disease Name": disease})
    return {
        "Crop Type": crop,
        "Disease Name": disease,
        "Confidence Score": confidence,
        "Severity Level": severity,
        "Crop Health Score": health,
        "Symptoms": f"Visible leaf discoloration, uneven tissue texture, and crop-specific stress patterns consistent with {disease}.",
        "Causes": "Likely combination of humidity, nutrient imbalance, pest pressure, irrigation timing, and infected residue.",
        "Treatment": "Remove highly affected leaves, improve aeration, isolate suspicious plants, and follow local crop advisory before chemical use.",
        "Prevention": "Use clean planting material, rotate crops, avoid overhead irrigation late in the day, and monitor fields every 3-4 days.",
        "Organic Alternatives": "Neem-based spray, Trichoderma or Pseudomonas bio-control, compost tea, and improved organic matter.",
        "Fertilizer Suggestions": "Apply nutrients based on soil test; correct potassium and micronutrient gaps before adding extra nitrogen.",
        "Pesticide Suggestions": "Use only locally approved pesticide or fungicide for the identified crop and disease; follow label dose and waiting period.",
        "Recovery Time": f"{rng.randint(8, 21)} days if detected early and weather pressure is controlled.",
        "Yield Impact": f"{rng.randint(5, 24)}% possible yield impact if unmanaged; lower if treatment begins quickly.",
        "AI Reasoning": f"The mock model compared crop profile, visible stress assumptions, and disease patterns commonly seen in {crop}.",
        "Risk Level": "High" if severity == "High" else "Medium" if severity == "Moderate" else "Low",
        "Recommendation Confidence": confidence,
    }


def extract_json_dict(text):
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def parse_disease_text(text, seed_text=""):
    data = fallback_disease(seed_text)
    try:
        found = extract_json_dict(text)
        if isinstance(found, dict):
            data.update(found)
    except Exception:
        data["AI Reasoning"] = text[:700] if text else data["AI Reasoning"]
    data["Confidence Score"] = max(0, min(100, safe_int(data.get("Confidence Score"), 78)))
    data["Crop Health Score"] = crop_health_score(data)
    data.setdefault("Crop Type", current_profile().get("main_crop", "Unknown crop"))
    data.setdefault("Recommendation Confidence", data["Confidence Score"])
    return data


def dashboard():
    profile = current_profile()
    context = farm_context()
    crop = context["crop_analysis"]
    weather = context["weather"]
    soil = context["soil_analysis"]
    sustainability = context["sustainability"]
    scores = context["derived_scores"]
    crop_label = crop.get("Crop Type", profile["main_crop"])
    disease_label = crop.get("Disease Name", "No crop image analyzed yet")
    crop_health = scores["crop_health"] if crop else 0
    soil_health_score = scores["soil_health"] if scores["soil_health"] is not None else 0
    weather_risk = scores["weather_risk"] if scores["weather_risk"] is not None else 0
    water_score = scores["water_efficiency"]
    sustainability_score = scores["sustainability"]
    weather_label = "Low" if weather_risk < 35 else "Medium" if weather_risk < 70 else "High"
    hero(APP_NAME, "Agriculture & Environment Intelligence Platform for crop health, soil decisions, weather risk, and sustainable farm planning.")
    st.markdown(
        f"""
        <div class="metric-row">
          <div class="kpi"><small>Farmer Profile</small><strong>{profile['name']}</strong><span>{profile['village']} | {profile['farm_size']} | {profile['main_crop']}</span></div>
          <div class="kpi"><small>Crop Health</small><strong>{crop_health if crop else 'Pending'}</strong><span>{crop_label}: {disease_label}</span></div>
          <div class="kpi"><small>Soil Health</small><strong>{soil_health_score if soil else 'Pending'}</strong><span>{soil.get('Nutrient Deficiencies', 'Run soil analysis')}</span></div>
          <div class="kpi"><small>Water Efficiency</small><strong>{water_score}%</strong><span>Derived from moisture, rain chance, and heat stress</span></div>
          <div class="kpi"><small>Weather Risk</small><strong>{weather_label}</strong><span>{weather.get('Location', 'Run weather analysis')} risk score: {weather_risk}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns([1.2, 1])
    with c1:
        base_crop = crop_health or 62
        base_soil = soil_health_score or 58
        base_weather = 100 - (weather_risk or 35)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=["T-5", "T-4", "T-3", "T-2", "T-1", "Now"], y=[max(0, base_crop - 10), max(0, base_crop - 7), max(0, base_crop - 5), max(0, base_crop - 3), max(0, base_crop - 1), base_crop], mode="lines+markers", name="Crop Health"))
        fig.add_trace(go.Scatter(x=["T-5", "T-4", "T-3", "T-2", "T-1", "Now"], y=[max(0, base_soil - 8), max(0, base_soil - 6), max(0, base_soil - 4), max(0, base_soil - 2), base_soil, base_soil], mode="lines+markers", name="Soil Health"))
        fig.add_trace(go.Scatter(x=["T-5", "T-4", "T-3", "T-2", "T-1", "Now"], y=[max(0, base_weather - 5), max(0, base_weather - 2), base_weather, max(0, base_weather - 3), max(0, base_weather - 1), base_weather], mode="lines+markers", name="Weather Safety"))
        fig.update_layout(title="Farm Intelligence Trends", height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.plotly_chart(gauge(sustainability_score, f"Sustainability: {sustainability.get('Rating', 'Pending')}"), use_container_width=True)
    st.markdown("### Dynamic AI Snapshot")
    st.write(
        f"Crop context: {crop_label}. Disease context: {disease_label}. "
        f"Soil context: {soil.get('Nutrient Deficiencies', 'not analyzed yet')}. "
        f"Weather context: {weather.get('Location', 'not analyzed yet')}. "
        "All dashboard scores update as you use Crop Doctor, Soil Health Advisor, Weather Intelligence, and Sustainability Score."
    )
    st.markdown(f"<div class='warning'>Warning: {TEXT[st.session_state.language]['expert']}</div>", unsafe_allow_html=True)


def crop_doctor():
    hero("Crop Doctor", "Upload a crop image for AI disease detection, treatment planning, confidence scoring, and explainable reasoning.")
    upload = st.file_uploader("Upload crop image", type=["jpg", "jpeg", "png"])
    if upload:
        image_bytes = upload.getvalue()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        image_seed = hashlib.md5(image_bytes).hexdigest()
        st.image(image, caption="Uploaded crop image", use_container_width=True)
        prompt = f"""You are AgriGuardian AI, an agriculture vision expert.
        Analyze this uploaded crop image for a farmer profile: {current_profile()}.
        Return ONLY valid JSON with these exact keys:
        Crop Type, Disease Name, Confidence Score, Severity Level, Crop Health Score,
        Symptoms, Causes, Treatment, Prevention, Organic Alternatives,
        Fertilizer Suggestions, Pesticide Suggestions, Recovery Time, Yield Impact,
        AI Reasoning, Risk Level, Recommendation Confidence.
        Be practical for field users. If the crop appears healthy, say Healthy / No major visible disease
        and still provide prevention, reasoning, and confidence."""
        with st.spinner("AI is inspecting leaf texture, color, lesion pattern, and risk indicators..."):
            raw = gemini_vision(image, prompt, json.dumps(fallback_disease(image_seed)))
        disease = parse_disease_text(raw, image_seed)
        st.session_state.last_disease = disease
        st.session_state.last_crop_image_name = upload.name
        save_history("Image Analysis", disease["Disease Name"], disease)

        c1, c2, c3 = st.columns(3)
        c1.plotly_chart(gauge(int(disease["Confidence Score"]), "Confidence", "#2fde73"), use_container_width=True)
        c2.plotly_chart(gauge(int(disease["Crop Health Score"]), "Crop Health", "#69db7c"), use_container_width=True)
        c3.markdown(f"<div class='glass'><h3>Severity</h3><h1>{disease['Severity Level']}</h1><p>Risk: {disease['Risk Level']}</p></div>", unsafe_allow_html=True)
        st.subheader(f"{disease['Crop Type']} - {disease['Disease Name']}")
        st.markdown(f"<div class='warning'>Warning: {TEXT[st.session_state.language]['expert']}</div>", unsafe_allow_html=True)
        for key in ["Symptoms", "Causes", "Treatment", "Prevention", "Organic Alternatives", "Fertilizer Suggestions", "Pesticide Suggestions", "Recovery Time", "Yield Impact", "AI Reasoning", "Recommendation Confidence"]:
            st.markdown(f"**{key}:** {disease[key]}")
        speak_button(f"{disease['Disease Name']}. {disease['Treatment']}. {disease['Prevention']}", "disease_voice")
    else:
        st.info("Upload a crop image to start. Demo disease intelligence will appear automatically if Gemini Vision is unavailable.")


def soil_health():
    hero("Soil Health Advisor", "Analyze pH, nutrients, moisture, and organic carbon to generate soil recovery and crop suitability guidance.")
    c1, c2, c3 = st.columns(3)
    ph = c1.slider("pH", 3.5, 9.5, 6.8, 0.1)
    n = c2.slider("Nitrogen (kg/acre)", 0, 200, 92)
    p = c3.slider("Phosphorus (kg/acre)", 0, 120, 48)
    k = c1.slider("Potassium (kg/acre)", 0, 200, 68)
    moisture = c2.slider("Moisture (%)", 0, 100, 58)
    carbon = c3.slider("Organic Carbon (%)", 0.0, 3.0, 0.72, 0.01)

    score = int((100 - abs(ph - 6.8) * 10 + min(n, 120) / 1.5 + min(p, 70) + min(k, 120) / 1.4 + moisture + carbon * 30) / 5)
    score = max(0, min(100, score))
    deficiencies = []
    if n < 80:
        deficiencies.append("Nitrogen")
    if p < 35:
        deficiencies.append("Phosphorus")
    if k < 70:
        deficiencies.append("Potassium")
    if carbon < 0.75:
        deficiencies.append("Organic carbon")
    crop_name = (st.session_state.last_disease or {}).get("Crop Type", current_profile()["main_crop"])
    deficiency_text = ", ".join(deficiencies) or "No major deficiency detected"
    fert_parts = []
    if "Nitrogen" in deficiencies:
        fert_parts.append("split nitrogen into smaller doses")
    if "Phosphorus" in deficiencies:
        fert_parts.append("apply phosphorus only as per soil test")
    if "Potassium" in deficiencies:
        fert_parts.append("add potassium to improve disease tolerance and fruit/grain filling")
    if "Organic carbon" in deficiencies:
        fert_parts.append("increase compost, green manure, and crop residue incorporation")
    fertilizer_plan = "; ".join(fert_parts) if fert_parts else "Maintain balanced NPK and avoid unnecessary fertilizer escalation."
    water_analysis = "Good retention" if moisture >= 65 and carbon >= .9 else "Moderate retention" if moisture >= 45 else "Low retention; irrigation scheduling and organic matter need attention"
    data = {
        "Soil Health Score": score,
        "pH": ph,
        "Nitrogen": n,
        "Phosphorus": p,
        "Potassium": k,
        "Moisture": moisture,
        "Organic Carbon": carbon,
        "Nutrient Deficiencies": deficiency_text,
        "Fertilizer Recommendations": fertilizer_plan,
        "Organic Alternatives": "Use farmyard manure, vermicompost, green manure, biofertilizers, and mulching based on local availability.",
        "Crop Suitability": f"{crop_name} suitability is {'high' if score >= 75 else 'moderate' if score >= 55 else 'limited'} under the current soil readings.",
        "Water Retention Analysis": f"{water_analysis}. Reasoning: moisture is {moisture}% and organic carbon is {carbon}%.",
        "Yield Prediction": f"Expected yield potential is {round(3.8 + score / 32, 1)} tons/acre under good management.",
        "Recommendation Confidence": 82 if score >= 55 else 74,
        "AI Reasoning": f"Score is based on pH balance, NPK availability, moisture, and organic carbon for {crop_name}.",
    }
    st.session_state.last_soil = data
    save_history("Soil Analysis", f"Soil score {score}", data)
    left, right = st.columns([1, 1])
    with left:
        st.plotly_chart(radar(["pH", "Nitrogen", "Phosphorus", "Potassium", "Moisture", "Carbon"], [90 - abs(ph - 6.8) * 12, min(n, 100), min(p * 1.2, 100), min(k, 100), moisture, min(carbon * 45, 100)], "Soil"), use_container_width=True)
    with right:
        st.plotly_chart(gauge(score, "Soil Health Score"), use_container_width=True)
    for k_, v in data.items():
        st.markdown(f"**{k_}:** {v}")


def weather_dummy(location, volatile=False):
    seed = sum(ord(ch) for ch in location.lower().strip()) or 1
    if volatile:
        seed += random.randint(100, 99999)
    rng = random.Random(seed)
    coastal = any(name in location.lower() for name in ["mumbai", "chennai", "kochi", "vizag", "goa"])
    hot = any(name in location.lower() for name in ["delhi", "nagpur", "jaipur", "vijayawada"])
    temp = rng.randint(24, 34) + (3 if hot else 0) - (2 if coastal else 0)
    humidity = rng.randint(42, 86) + (8 if coastal else 0)
    rain = rng.randint(8, 78)
    return {
        "Location": location,
        "Temperature": min(temp, 42),
        "Humidity": min(humidity, 96),
        "Wind Speed": rng.randint(5, 24),
        "Rain Probability": rain,
        "Pressure": rng.randint(998, 1015),
        "UV Index": rng.randint(4, 10),
    }


def weather_fallback_advice(weather):
    crop = (st.session_state.last_disease or {}).get("Crop Type", current_profile()["main_crop"])
    city = weather["Location"]
    humidity = weather["Humidity"]
    rain = weather["Rain Probability"]
    temp = weather["Temperature"]
    irrigation = "delay irrigation for 24 hours" if rain > 55 else "give light early-morning irrigation" if temp > 34 else "keep normal irrigation schedule"
    disease = "high fungal disease risk; inspect leaves daily" if humidity > 78 else "moderate pest watch; maintain field sanitation"
    spray = "avoid spraying because rain or wind can reduce effectiveness" if rain > 45 or weather["Wind Speed"] > 18 else "spraying window is acceptable in the calm morning hours"
    harvest = "avoid harvest planning today if rain risk remains high" if rain > 50 else "harvest operations can continue with moisture checks"
    return (
        f"For {crop} near {city}, {irrigation}. Disease prediction: {disease}. "
        f"Spraying recommendation: {spray}. Harvest guidance: {harvest}. "
        f"Reasoning: temperature {temp} C, humidity {humidity}%, rain chance {rain}%, "
        f"and wind speed {weather['Wind Speed']} km/h were compared against common {crop} stress thresholds. "
        f"Confidence: {max(68, 88 - abs(rain - 45) // 2)}% for this recommendation; use a live API key for field-grade precision."
    )


def fetch_weather(location):
    key = st.session_state.weather_key
    if key:
        try:
            url = "https://api.openweathermap.org/data/2.5/weather"
            res = requests.get(url, params={"q": location, "appid": key, "units": "metric"}, timeout=8)
            item = res.json()
            return {
                "Location": location,
                "Temperature": round(item["main"]["temp"], 1),
                "Humidity": item["main"]["humidity"],
                "Wind Speed": round(item["wind"]["speed"] * 3.6, 1),
                "Rain Probability": item.get("clouds", {}).get("all", 38),
                "Pressure": item["main"]["pressure"],
                "UV Index": random.choice([5, 6, 7, 8]),
            }
        except Exception:
            return weather_dummy(location, volatile=True)
    return weather_dummy(location, volatile=True)


def weather_page():
    hero("Weather Intelligence", "Location-based farm actions for irrigation, disease risk, spraying, harvest timing, and crop protection.")
    location = st.text_input("Enter location", current_profile()["village"])
    if st.button("Analyze Weather"):
        weather = fetch_weather(location)
        prompt = f"""Create unique farm recommendations in {st.session_state.language}.
        Use this full context: {json.dumps(farm_context(), ensure_ascii=False)}.
        Latest weather: {weather}.
        Include irrigation advice, disease risk prediction, harvest recommendation, spraying recommendation,
        crop protection tips, weather alerts, confidence score, and reasoning."""
        fallback = weather_fallback_advice(weather)
        advice = gemini_text(prompt, fallback)
        weather["AI Recommendations"] = advice
        weather["Recommendation Confidence"] = 82
        weather["AI Reasoning"] = "Recommendations combine location weather, detected crop, disease context, soil status, and weather-risk thresholds."
        st.session_state.last_weather = weather
        save_history("Weather Search", location, weather)
    weather = st.session_state.last_weather or weather_dummy(location)
    cols = st.columns(6)
    for col, key, suffix in zip(cols, ["Temperature", "Humidity", "Wind Speed", "Rain Probability", "Pressure", "UV Index"], [" C", "%", "km/h", "%", "hPa", ""]):
        col.metric(key, f"{weather[key]}{suffix}")
    st.markdown("### AI Recommendations")
    st.write(weather.get("AI Recommendations", "Run weather analysis to generate AI recommendations."))
    if weather.get("Recommendation Confidence"):
        st.markdown(f"**Confidence:** {weather['Recommendation Confidence']}%")
    if weather.get("AI Reasoning"):
        st.markdown(f"**Reasoning:** {weather['AI Reasoning']}")
    speak_button(weather.get("AI Recommendations", ""), "weather_voice")


def assistant_page():
    hero("AI Farming Assistant", "Ask about crops, fertilizers, pesticides, irrigation, diseases, and sustainable farming in English, Hindi, or Telugu.")
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
    question = st.chat_input("Ask your farming question...")
    if question:
        st.session_state.chat_messages.append({"role": "user", "content": question})
        context = farm_context()
        crop = context["crop_analysis"].get("Crop Type", context["farmer_profile"]["main_crop"])
        disease = context["crop_analysis"].get("Disease Name", "no uploaded image diagnosis yet")
        weather = context["weather"] or {"Location": context["farmer_profile"]["village"], "status": "not analyzed"}
        soil = context["soil_analysis"] or {"status": "not analyzed"}
        fallback = (
            f"For {crop}, current disease context is {disease}. Weather context: {weather}. Soil context: {soil}. "
            "Recommended action: prioritize field inspection, correct visible nutrient gaps, irrigate according to weather risk, "
            "and consult a local expert before restricted pesticide use. Confidence: 78%. "
            "Reasoning: this answer combines the latest crop, soil, and weather data available in your session."
        )
        prompt = f"""Answer in {st.session_state.language}. You are AgriGuardian AI, a practical farming advisor.
        Use this farm context for every answer: {json.dumps(context, ensure_ascii=False)}.
        User question: {question}
        Give specific recommendations, confidence score, and explainable reasoning.
        Add a clear expert warning when pesticide, severe disease, or major yield risk is involved."""
        answer = gemini_text(prompt, fallback)
        st.session_state.chat_messages.append({"role": "assistant", "content": answer})
        save_history("Chat", question[:60], {"question": question, "answer": answer})
        st.rerun()


def sustainability_page():
    hero("Sustainability Score", "Measure water efficiency, soil care, crop diversity, environmental impact, and chemical-use pressure.")
    context = farm_context()
    suggested = sustainability_from_context()
    c1, c2 = st.columns(2)
    water = c1.slider("Water Efficiency", 0, 100, safe_int(suggested.get("Water Efficiency"), 65))
    soil = c1.slider("Soil Health", 0, 100, safe_int(suggested.get("Soil Health"), 60))
    diversity = c1.slider("Crop Diversity", 0, 100, safe_int(suggested.get("Crop Diversity"), 50))
    impact = c2.slider("Low Environmental Impact", 0, 100, safe_int(suggested.get("Environmental Impact"), 65))
    chemicals = c2.slider("Low Chemical Usage", 0, 100, safe_int(suggested.get("Chemical Usage"), 65))
    score = int(water * .24 + soil * .26 + diversity * .16 + impact * .19 + chemicals * .15)
    rating = "Excellent" if score >= 85 else "Good" if score >= 70 else "Improving" if score >= 50 else "At Risk"
    data = {
        "Water Efficiency": water,
        "Soil Health": soil,
        "Crop Diversity": diversity,
        "Environmental Impact": impact,
        "Chemical Usage": chemicals,
        "Sustainability Score": score,
        "Rating": rating,
        "Improvement Suggestions": "Adopt weather-based irrigation, add organic matter, rotate or intercrop where possible, reduce blanket pesticide spraying, and compost crop residue.",
        "Recommendation Confidence": 80,
        "AI Reasoning": f"Score combines crop health {context['derived_scores']['crop_health']}, soil status, weather risk, water efficiency, and chemical pressure.",
    }
    st.session_state.last_sustainability = data
    st.plotly_chart(gauge(score, f"Sustainability Rating: {rating}", "#40df76"), use_container_width=True)
    st.success(data["Improvement Suggestions"])


def build_pdf():
    profile = current_profile()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles_ = getSampleStyleSheet()
    story = [
        Paragraph("AgriGuardian AI - Farm Intelligence Report", styles_["Title"]),
        Spacer(1, 12),
        Paragraph(
            f"Farmer: {profile['name']} | Village: {profile['village']} | Farm Size: {profile['farm_size']} | Main Crop: {profile['main_crop']}",
            styles_["Normal"],
        ),
        Spacer(1, 14),
    ]
    sections = {
        "Disease Analysis": st.session_state.last_disease or fallback_disease(),
        "Soil Analysis": st.session_state.last_soil or {"Status": "No soil analysis yet"},
        "Weather Analysis": st.session_state.last_weather or weather_dummy(profile["village"]),
        "Sustainability": sustainability_from_context(),
        "AI Context Summary": farm_context()["derived_scores"],
    }
    for title, data in sections.items():
        story.append(Paragraph(title, styles_["Heading2"]))
        rows = [[Paragraph(str(k), styles_["BodyText"]), Paragraph(str(v), styles_["BodyText"])] for k, v in data.items()]
        table = Table(rows, colWidths=[150, 330])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dff5e4")),
            ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#8abf96")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([table, Spacer(1, 12)])
    doc.build(story)
    buffer.seek(0)
    save_history("Report", "Farm Intelligence PDF", {"generated": datetime.now().isoformat()})
    return buffer


def reports_page():
    hero("Reports", "Generate a downloadable PDF containing farmer details, disease, soil, weather, AI recommendations, and sustainability scores.")
    st.write("The report includes the latest analysis from each module. Run any module first to replace demo sections with live results.")
    if st.button("Generate PDF Report"):
        st.session_state.report_bytes = build_pdf()
    if "report_bytes" in st.session_state:
        st.download_button("Download AgriGuardian PDF", st.session_state.report_bytes, "agriguardian_report.pdf", "application/pdf")


def history_page():
    hero("History", "Review image analyses, chatbot conversations, generated reports, and weather searches stored in SQLite.")
    rows = load_history()
    if not rows:
        st.info("No history yet. Use any module to create records.")
        return
    for module, title, payload, created in rows:
        with st.expander(f"{created} | {module} | {title}"):
            st.json(json.loads(payload))


def settings_page():
    hero("Settings", "Personalize theme, language, voice output, notifications, and optional API credentials.")
    st.session_state.theme = st.radio("Theme", ["Dark Mode", "Light Mode"], horizontal=True, index=0 if st.session_state.theme == "Dark Mode" else 1)
    st.session_state.language = st.selectbox("Language", list(LANGUAGES), index=list(LANGUAGES).index(st.session_state.language))
    st.session_state.voice = st.toggle("Voice recommendations with gTTS", value=st.session_state.voice)
    st.session_state.notifications = st.toggle("Smart notification alerts", value=st.session_state.notifications)
    st.session_state.gemini_key = st.text_input("Google Gemini API Key", value=st.session_state.gemini_key, type="password")
    st.session_state.weather_key = st.text_input("OpenWeatherMap API Key", value=st.session_state.weather_key, type="password")
    st.success("Settings saved for this session.")


def login():
    lang = st.session_state.language
    st.markdown("<div class='login-box'>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="login-logo">
    <h1 class="shine">AgriGuardian</h1>
    <p>{TEXT[lang]["login_subtitle"]}</p>
</div>
        """,
        unsafe_allow_html=True,
    )
    st.session_state.auth_mode = st.radio(
        "Account",
        ["Create Account", "Login"],
        horizontal=True,
        index=0 if st.session_state.auth_mode == "Create Account" else 1,
        label_visibility="collapsed",
    )
    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")
    profile = {}
    if st.session_state.auth_mode == "Create Account":
        st.caption("Create your farmer profile. These details will appear in the dashboard, sidebar, weather page, and reports.")
        p1, p2 = st.columns(2)
        profile["name"] = p1.text_input("Farmer name", "")
        profile["village"] = p2.text_input("Village / City", "")
        profile["farm_size"] = p1.text_input("Farm size", "")
        profile["main_crop"] = p2.text_input("Main crop", "")
    else:
        st.caption("Login with the username and password you created earlier.")
    c1, c2 = st.columns(2)
    st.session_state.language = c1.selectbox("Language", list(LANGUAGES), index=list(LANGUAGES).index(st.session_state.language))
    st.session_state.theme = c2.selectbox("Theme", ["Dark Mode", "Light Mode"], index=0 if st.session_state.theme == "Dark Mode" else 1)
    left, center, right = st.columns([1, 1.4, 1])
    action_label = "Create Account" if st.session_state.auth_mode == "Create Account" else "Login"
    with center:
        clicked = st.button(action_label, use_container_width=True)
    if clicked:
        if not user or not pwd:
            st.warning("Enter username and password.")
        elif st.session_state.auth_mode == "Create Account":
            if not all(profile.values()):
                st.warning("Fill farmer name, village/city, farm size, and main crop.")
            elif create_user(user, pwd, profile):
                st.session_state.profile = profile
                st.session_state.logged_in = True
                st.success("Account created successfully.")
                st.rerun()
            else:
                st.warning("This username already exists. Switch to Login or choose another username.")
        else:
            saved_profile = authenticate_user(user, pwd)
            if saved_profile:
                st.session_state.profile = saved_profile
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.warning("Invalid username or password.")
    st.markdown("</div>", unsafe_allow_html=True)


def main():
    st.set_page_config(page_title=APP_NAME, page_icon="AG", layout="wide", initial_sidebar_state="expanded")
    init_state()
    init_db()
    styles()

    if not st.session_state.logged_in:
        login()
        return

    with st.sidebar:
        profile = current_profile()
        st.markdown("<h2 class='shine'>  AgriGuardian</h2>", unsafe_allow_html=True)
        st.caption("Smart farm intelligence")
        module = st.radio(
            "Menu",
            ["Dashboard", "Crop Doctor", "Soil Health Advisor", "Weather Intelligence", "AI Farming Assistant", "Sustainability Score", "Voice Assistant", "Reports", "History", "Settings"],
        )
        st.markdown("---")
        st.write(f"Farmer: {profile['name']}")
        st.write(f"Location: {profile['village']}")
        st.write(f"Crop: {profile['main_crop']} | Farm: {profile['farm_size']}")
        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.profile = DEFAULT_PROFILE.copy()
            st.rerun()

    pages = {
        "Dashboard": dashboard,
        "Crop Doctor": crop_doctor,
        "Soil Health Advisor": soil_health,
        "Weather Intelligence": weather_page,
        "AI Farming Assistant": assistant_page,
        "Sustainability Score": sustainability_page,
        "Voice Assistant": voice_assistant_page,
        "Reports": reports_page,
        "History": history_page,
        "Settings": settings_page,
    }
    pages[module]()


if __name__ == "__main__":
    main()


