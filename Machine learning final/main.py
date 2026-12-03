"""The Zodiac · Egypt Property Price Estimator — Streamlit app (Arabic / English).

Run with:  streamlit run main.py
Needs, in the same folder: predictor.py, model_buy.joblib, model_rent.joblib, app_metadata.json
"""
from __future__ import annotations

import html
from pathlib import Path
from string import capwords

import streamlit as st

from predictor import (CATEGORY_LABELS, OTHER_COMPOUND, REQUIRED_FILES, ArtifactError, Estimate, PricePredictor,
                       PropertyInput, format_compact)

APP_DIR = Path(__file__).resolve().parent

st.set_page_config(page_title="The Zodiac · Egypt Property Price Estimator", page_icon="🏠", layout="centered",
                   initial_sidebar_state="expanded")

# ----------------------------------------------------------------------------- palette
BG, CARD, BORDER, SIDEBAR = "#0B1120", "#151E32", "#26354D", "#081B3A"
BLUE, VIOLET, CYAN = "#3B82F6", "#A78BFA", "#22D3EE"
TEXT, MUTED = "#F1F5F9", "#94A3B8"
GREEN, AMBER, RED = "#10B981", "#F59E0B", "#EF4444"

# ----------------------------------------------------------------------------- translations
T = {
    "en": {
        "title": "Egypt Property Price Estimator",
        "subtitle": "Choose what you want to price, describe the property, and get an estimate with a likely range.",
        "language": "Language",
        "about": "About",
        "about_text": "Estimates the **asking price** (for sale) or the **monthly rent** of a property in Egypt, "
                     "using machine-learning models trained on {size} cleaned listings.",
        "many": "hundreds of thousands of",
        "quality": "Model quality",
        "quality_cap": "Measured on listings the models never saw during training.",
        "quality_line": "R² {r2:.3f} · typical error {mape:.1f}% · {w20:.0f}% within ±20%",
        "good": "Good to know",
        "good_text": "- Estimates are based on **asking prices**, not final transaction prices.\n"
                     "- The range shows where 80% of the test estimates fell around the true value.\n"
                     "- Compounds missing from the list get a less precise, area-level estimate.",
        "listing_type": "Listing type",
        "location": "Location",
        "city": "City / governorate",
        "area": "Area",
        "compound": "Compound / neighbourhood",
        "compound_help": "Pick 'Other' if yours is not listed; the estimate will be less precise.",
        "other": "Other",
        "property": "Property",
        "ptype": "Property type",
        "completion": "Completion status",
        "furnishing": "Furnishing",
        "payment": "Payment method",
        "area_m2": "Area (m²)",
        "bedrooms": "Bedrooms",
        "bathrooms": "Bathrooms",
        "amenities": "Amenities",
        "amenities_q": "What does the property offer?",
        "amenities_ph": "Select amenities (optional)",
        "estimate_btn": "Estimate price",
        "estimating": "Estimating…",
        "loading": "Loading models…",
        "warn_small": "{a:,.0f} m² is smaller than any property in the training data (min {lo:,.0f} m²), "
                      "so the estimate may be unreliable.",
        "warn_other": "This compound is not in the training data. The estimate relies on the area only and is less precise.",
        "fail": "The estimate could not be computed: {e}",
        "eyebrow_rent": "Estimated monthly rent",
        "eyebrow_buy": "Estimated asking price",
        "unit_rent": "EGP / month",
        "unit_buy": "EGP",
        "range": "Likely range",
        "conf": "AI confidence",
        "conf_high": "High",
        "conf_mid": "Moderate",
        "conf_low": "Low",
        "ppm": "Price per m²",
        "ppm_help": "EGP per square metre",
        "median": "Compound median / m²",
        "median_na": "No reference available for this location.",
        "vs_median": "{d:+.0f}% vs median",
        "err": "Typical model error",
        "err_help": "{w:.0f}% of test estimates were within ±20% of the real price.",
        "estimate_for": "Estimate for",
        "bed": "bed",
        "bath": "bath",
        "created_by": "Created by",
        "author": "Mahamed Osama",
        "project": "This is The Zodiac project",
        "tagline": "Beyond time, beyond limits",
        "buy": "For sale", "rent": "For rent",
    },
    "ar": {
        "title": "مُقدِّر أسعار العقارات في مصر",
        "subtitle": "اختار نوع الإعلان، وصّف العقار، وهتاخد تقدير للسعر مع النطاق المتوقع.",
        "language": "اللغة",
        "about": "عن التطبيق",
        "about_text": "بيقدّر **سعر الطلب** (للبيع) أو **الإيجار الشهري** لأي عقار في مصر "
                     "باستخدام موديلات ذكاء اصطناعي متدرّبة على {size} إعلان بعد التنضيف.",
        "many": "مئات الآلاف من",
        "quality": "جودة الموديل",
        "quality_cap": "اتقاس على إعلانات الموديل ما شافهاش وقت التدريب.",
        "quality_line": "R² {r2:.3f} · متوسط الخطأ {mape:.1f}% · {w20:.0f}% ضمن ±20%",
        "good": "لازم تعرف",
        "good_text": "- التقديرات مبنية على **أسعار الطلب** مش أسعار البيع النهائية.\n"
                     "- النطاق بيوضّح فين وقعت 80% من تقديرات الاختبار حوالين القيمة الحقيقية.\n"
                     "- الكمبوندات اللي مش في القايمة بتاخد تقدير أقل دقة على مستوى المنطقة.",
        "listing_type": "نوع الإعلان",
        "location": "الموقع",
        "city": "المدينة / المحافظة",
        "area": "المنطقة",
        "compound": "الكمبوند / الحي",
        "compound_help": "اختار «تانية» لو الكمبوند بتاعك مش موجود؛ التقدير هيبقى أقل دقة.",
        "other": "تانية",
        "property": "العقار",
        "ptype": "نوع العقار",
        "completion": "حالة التسليم",
        "furnishing": "التشطيب والفرش",
        "payment": "طريقة الدفع",
        "area_m2": "المساحة (م²)",
        "bedrooms": "عدد الغرف",
        "bathrooms": "عدد الحمامات",
        "amenities": "المميزات",
        "amenities_q": "العقار فيه إيه؟",
        "amenities_ph": "اختار المميزات (اختياري)",
        "estimate_btn": "قدّر السعر",
        "estimating": "بنحسب التقدير…",
        "loading": "بنحمّل الموديلات…",
        "warn_small": "{a:,.0f} م² أصغر من أي عقار في بيانات التدريب (أقل مساحة {lo:,.0f} م²)، "
                      "فالتقدير ممكن ما يبقاش دقيق.",
        "warn_other": "الكمبوند ده مش في بيانات التدريب. التقدير بيعتمد على المنطقة بس وبالتالي أقل دقة.",
        "fail": "معرفناش نحسب التقدير: {e}",
        "eyebrow_rent": "الإيجار الشهري المتوقع",
        "eyebrow_buy": "سعر الطلب المتوقع",
        "unit_rent": "جنيه / شهر",
        "unit_buy": "جنيه",
        "range": "النطاق المتوقع",
        "conf": "ثقة الذكاء الاصطناعي",
        "conf_high": "عالية",
        "conf_mid": "متوسطة",
        "conf_low": "ضعيفة",
        "ppm": "سعر المتر",
        "ppm_help": "جنيه لكل متر مربع",
        "median": "متوسط سعر المتر في الكمبوند",
        "median_na": "مفيش مرجع متاح للمكان ده.",
        "vs_median": "{d:+.0f}% عن المتوسط",
        "err": "متوسط خطأ الموديل",
        "err_help": "{w:.0f}% من تقديرات الاختبار كانت ضمن ±20% من السعر الحقيقي.",
        "estimate_for": "التقدير ده لـ",
        "bed": "غرف",
        "bath": "حمام",
        "created_by": "تم الإنشاء بواسطة",
        "author": "محمد أسامة",
        "project": "ده مشروع ذا زودياك",
        "tagline": "ما وراء الزمن، ما وراء الحدود",
        "buy": "للبيع", "rent": "للإيجار",
    },
}

# Common data values -> Arabic (anything not listed simply stays in English).
LOC_AR = {
    "cairo": "القاهرة", "giza": "الجيزة", "alexandria": "الإسكندرية", "new cairo": "القاهرة الجديدة",
    "6th of october": "السادس من أكتوبر", "sheikh zayed": "الشيخ زايد", "north coast": "الساحل الشمالي",
    "red sea": "البحر الأحمر", "ain sokhna": "العين السخنة", "new capital": "العاصمة الإدارية",
    "5th settlement": "التجمع الخامس", "fifth settlement": "التجمع الخامس", "maadi": "المعادي",
    "nasr city": "مدينة نصر", "heliopolis": "مصر الجديدة", "mokattam": "المقطم", "zamalek": "الزمالك",
    "dokki": "الدقي", "mohandessin": "المهندسين", "sharm el sheikh": "شرم الشيخ", "hurghada": "الغردقة",
    "mansoura": "المنصورة", "dakahlia": "الدقهلية", "sharqia": "الشرقية", "qalyubia": "القليوبية",
}
TOKEN_AR = {
    "apartment": "شقة", "villa": "فيلا", "duplex": "دوبلكس", "penthouse": "بنتهاوس", "townhouse": "تاون هاوس",
    "twin house": "توين هاوس", "twinhouse": "توين هاوس", "studio": "ستوديو", "chalet": "شاليه",
    "furnished": "مفروش", "unfurnished": "من غير فرش", "semi furnished": "نصف مفروش", "semi-furnished": "نصف مفروش",
    "cash": "كاش", "installment": "تقسيط", "installments": "تقسيط", "mortgage": "تمويل عقاري",
    "completed": "جاهز", "off plan": "قيد الإنشاء", "off-plan": "قيد الإنشاء", "primary": "أولي",
    "resale": "إعادة بيع", "ready": "جاهز", "under construction": "تحت الإنشاء",
    "pool": "حمام سباحة", "swimming pool": "حمام سباحة", "gym": "جيم", "garden": "حديقة", "parking": "جراج",
    "security": "أمن", "balcony": "بلكونة", "elevator": "مصعد", "central ac": "تكييف مركزي", "maids room": "أوضة خدم",
    "pets allowed": "يسمح بالحيوانات", "view": "إطلالة", "built in wardrobes": "دريسنج مدمج",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@400;500;700&family=Cairo:wght@400;600;700&display=swap');

html, body, [class*="css"], .stApp {{ font-family: 'Inter', 'Cairo', sans-serif; }}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main {{ background: {BG} !important; color: {TEXT} !important; }}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child, [data-testid="stSidebarContent"] {{ background: {SIDEBAR} !important; }}
[data-testid="stExpander"] details {{ background: rgba(255,255,255,.03) !important; border: 1px solid {BORDER} !important; border-radius: 10px !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {{ color: {TEXT} !important; }}
[data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlockBorderWrapper"] {{ background: {CARD} !important; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{ background: {CARD} !important; }}
.stButton > button:not([kind="primary"]) {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 2rem; }}
#MainMenu, footer {{ visibility: hidden; }}

h1, h2, h3, h4 {{ font-family: 'Plus Jakarta Sans', 'Cairo', sans-serif !important; color: {TEXT} !important; letter-spacing: -.01em; }}
p, label, span, li, .stMarkdown {{ color: {TEXT}; }}
[data-testid="stCaptionContainer"], .stCaption, small {{ color: {MUTED} !important; }}
label p {{ color: {MUTED} !important; font-size: .85rem !important; font-weight: 500 !important; }}

/* sidebar */
[data-testid="stSidebar"] {{ background: {SIDEBAR}; border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] * {{ color: {TEXT}; }}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {{ color: {MUTED} !important; }}

/* cards (bordered containers) */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {CARD}; border: 1px solid {BORDER} !important; border-radius: 12px; }}

/* inputs */
[data-baseweb="select"] > div, .stTextInput [data-baseweb="input"] {{
    background: {BG} !important; border-color: {BORDER} !important; border-radius: 10px !important; color: {TEXT} !important; }}
[data-baseweb="select"] div {{ color: {TEXT} !important; }}
/* number input: one clean box, transparent inner parts, flat +/- buttons */
.stNumberInput [data-baseweb="input"], .stNumberInput [data-baseweb="base-input"] {{ background: transparent !important; border: none !important; box-shadow: none !important; }}
[data-testid="stNumberInputContainer"] {{ background: {BG} !important; border: 1px solid {BORDER} !important; border-radius: 10px !important; overflow: hidden; direction: ltr; }}
[data-testid="stNumberInputContainer"]:focus-within {{ border-color: {BLUE} !important; box-shadow: 0 0 0 1px {BLUE}; }}
.stNumberInput input {{ background: transparent !important; color: {TEXT} !important; font-family: 'JetBrains Mono', monospace !important; font-variant-numeric: tabular-nums; text-align: center !important; border: none !important; }}
.stNumberInput button {{ background: {CARD} !important; color: {MUTED} !important; border: none !important; border-left: 1px solid {BORDER} !important; border-radius: 0 !important; }}
.stNumberInput button:hover {{ background: rgba(59,130,246,.2) !important; color: {TEXT} !important; }}
[data-baseweb="tag"] {{ background: rgba(59,130,246,.18) !important; border: 1px solid {BLUE}; }}
[data-baseweb="popover"] li {{ background: {CARD} !important; color: {TEXT} !important; }}
[data-baseweb="popover"] li:hover {{ background: rgba(59,130,246,.18) !important; }}
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within {{ border-color: {BLUE} !important; box-shadow: 0 0 0 1px {BLUE}; }}

/* radio (listing type / language) */
[role="radiogroup"] label {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; padding: .35rem .9rem; }}
[role="radiogroup"] label:has(input:checked) {{ border-color: {BLUE}; background: rgba(59,130,246,.15); }}

/* primary button */
.stButton > button[kind="primary"] {{
    background: {BLUE}; border: 1px solid {BLUE}; color: #fff; font-weight: 600; border-radius: 10px;
    padding: .6rem 1.6rem; font-family: 'Plus Jakarta Sans', 'Cairo', sans-serif; transition: all .15s ease; }}
.stButton > button[kind="primary"]:hover {{ background: #2F6FE0; border-color: {CYAN}; box-shadow: 0 0 0 3px rgba(34,211,238,.18); }}

/* alerts */
[data-testid="stAlert"] {{ border-radius: 10px; }}

/* hero KPI */
.hero {{ border: 1px solid {BORDER}; background: linear-gradient(135deg, {CARD} 0%, #12203A 100%);
        border-radius: 12px; padding: 1.5rem 1.7rem; margin: .5rem 0 1rem 0; position: relative; overflow: hidden; }}
.hero::before {{ content: ""; position: absolute; inset: 0 auto 0 0; width: 4px; background: {BLUE}; }}
[dir="rtl"] .hero::before {{ inset: 0 0 0 auto; }}
.hero .top {{ display: flex; justify-content: space-between; align-items: center; gap: .8rem; flex-wrap: wrap; }}
.hero .eyebrow {{ font-size: .75rem; letter-spacing: .12em; text-transform: uppercase; color: {MUTED}; font-weight: 600; }}
.badge {{ display: inline-flex; align-items: center; gap: .45rem; font-size: .75rem; font-weight: 600; color: {CYAN};
         background: rgba(34,211,238,.10); border: 1px solid rgba(34,211,238,.35); border-radius: 999px; padding: .2rem .7rem; }}
.badge .dot {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; }}
.badge .mono {{ font-family: 'JetBrains Mono', monospace; }}
.hero .price {{ font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; direction: ltr;
               font-size: 2.9rem; font-weight: 700; line-height: 1.15; margin: .5rem 0 .2rem 0; color: {TEXT}; }}
[dir="rtl"] .hero .price {{ text-align: right; }}
.hero .unit {{ font-family: 'Inter', 'Cairo', sans-serif; font-size: 1rem; font-weight: 500; color: {MUTED}; margin: 0 .5rem; }}
.hero .range {{ font-size: .95rem; color: {MUTED}; }}
.hero .range .mono, .hero .exact {{ font-family: 'JetBrains Mono', monospace; direction: ltr; unicode-bidi: isolate; }}
.hero .range .mono {{ color: {VIOLET}; font-weight: 500; }}
.hero .exact {{ font-size: .8rem; color: {MUTED}; margin-top: .35rem; }}

/* metrics */
[data-testid="stMetric"] {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; padding: .9rem 1rem; }}
[data-testid="stMetricLabel"] * {{ color: {MUTED} !important; font-size: .8rem !important; }}
[data-testid="stMetricValue"] {{ font-family: 'JetBrains Mono', monospace !important; font-variant-numeric: tabular-nums; color: {TEXT}; }}
[data-testid="stMetricDelta"] {{ font-family: 'JetBrains Mono', monospace; }}

/* quality lines in sidebar */
.q-name {{ font-weight: 600; margin-top: .6rem; }}
.q-line {{ font-family: 'JetBrains Mono', monospace; font-size: .78rem; color: {MUTED}; direction: ltr; unicode-bidi: isolate; }}

/* footer */
.zfooter {{ margin-top: 2.5rem; padding: 1.1rem 0 .4rem 0; border-top: 1px solid {BORDER};
           display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }}
.zfooter .by {{ color: {MUTED}; font-size: .88rem; }}
.zfooter .by b {{ color: {TEXT}; font-weight: 600; }}
.zfooter .brand {{ display: flex; align-items: center; gap: .7rem; color: {MUTED}; font-size: .88rem; }}
.zfooter .brand .name {{ color: {TEXT}; font-weight: 600; font-family: 'Plus Jakarta Sans', 'Cairo', sans-serif; }}
.zfooter .brand .tag {{ font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; }}
</style>
"""

RTL_CSS = """
<style>
[data-testid="stAppViewContainer"], [data-testid="stSidebar"] { direction: rtl; text-align: right; font-family: 'Cairo', 'Inter', sans-serif; }
h1, h2, h3, h4, .stButton > button { font-family: 'Cairo', 'Plus Jakarta Sans', sans-serif !important; }
[data-testid="stMetricValue"], [data-testid="stMetricDelta"] { direction: ltr; text-align: right; }
[data-baseweb="select"] * { text-align: right; }
</style>
"""

# Zodiac logo (re-drawn as SVG so it can follow the theme colours).
LOGO_SVG = f"""<svg width="{{size}}" height="{{size}}" viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" aria-label="The Zodiac logo">
<defs><linearGradient id="zg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TEXT}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>
<g fill="none" stroke="url(#zg)" stroke-width="2.2" stroke-linecap="round">
<path d="M62 44 A66 66 0 0 0 36 88"/><path d="M138 44 A66 66 0 0 1 164 88"/>
<path d="M36 112 A66 66 0 0 0 62 156"/><path d="M164 112 A66 66 0 0 1 138 156"/></g>
<g fill="url(#zg)">
<path d="M100 14 L104 32 L122 36 L104 40 L100 58 L96 40 L78 36 L96 32 Z" transform="translate(0 -4) scale(1 1)" opacity=".0"/>
<path d="M100 18 L103.5 32.5 L118 36 L103.5 39.5 L100 54 L96.5 39.5 L82 36 L96.5 32.5 Z" transform="translate(0 -6)"/>
<path d="M100 146 L103.5 160.5 L118 164 L103.5 167.5 L100 182 L96.5 167.5 L82 164 L96.5 160.5 Z" transform="translate(0 6)"/>
<circle cx="24" cy="100" r="6"/><circle cx="176" cy="100" r="6"/></g>
<text x="100" y="128" text-anchor="middle" font-family="'Cormorant Garamond','Playfair Display',Georgia,serif" font-size="96" font-weight="600" fill="url(#zg)">Z</text>
</svg>"""


LOGO_PATH = APP_DIR / "assets" / "zodiac_logo.png"


@st.cache_data(show_spinner=False)
def _logo_b64() -> str:
    import base64
    try:
        return base64.b64encode(LOGO_PATH.read_bytes()).decode()
    except OSError:
        return ""


def logo(size: int) -> str:
    b64 = _logo_b64()
    if b64:
        return (f'<img src="data:image/png;base64,{b64}" width="{size}" height="{size}" alt="The Zodiac" '
                f'style="border-radius:22%;display:block">')
    return LOGO_SVG.replace("{size}", str(size))


st.markdown(CSS, unsafe_allow_html=True)

# ----------------------------------------------------------------------------- language
with st.sidebar:
    lang_choice = st.radio("Language / اللغة", ["العربية", "English"], horizontal=True, key="lang_choice")
lang = "ar" if lang_choice == "العربية" else "en"
tr = T[lang]
if lang == "ar":
    st.markdown(RTL_CSS, unsafe_allow_html=True)


def category_label(c: str) -> str:
    return tr.get(c) if c in ("buy", "rent") else CATEGORY_LABELS.get(c, c)


# ----------------------------------------------------------------------------- helpers
def label(value: str, kind: str = "attr") -> str:
    """Readable label; Arabic translation where known, English otherwise."""
    if value == OTHER_COMPOUND:
        return tr["other"]
    raw = str(value).replace("_", " ").strip()
    low = raw.lower()
    if lang == "ar":
        if kind == "loc" and low in LOC_AR:
            return LOC_AR[low]
        if kind == "attr":
            if low in TOKEN_AR:
                return TOKEN_AR[low]
            parts = low.replace("off plan", "off-plan").split()
            if parts and all(p in TOKEN_AR for p in parts):
                return " · ".join(TOKEN_AR[p] for p in parts)
    text = raw.replace("off plan", "off-plan")
    if kind == "attr" and text.endswith(" primary"):
        text = text[: -len(" primary")] + " · primary"
    return capwords(text)


def loc_label(v: str) -> str:
    return label(v, "loc")


def default_index(options: list, preferred: str) -> int:
    return options.index(preferred) if preferred in options else 0


@st.cache_resource(show_spinner="Loading models…")
def load_predictor() -> PricePredictor:
    return PricePredictor(APP_DIR)


def installed_versions() -> str:
    import sys
    from importlib import metadata
    lines = [f"python        {sys.version.split()[0]}"]
    for dist in ("scikit-learn", "xgboost", "lightgbm", "pandas", "numpy", "joblib", "streamlit"):
        try:
            lines.append(f"{dist:<13s} {metadata.version(dist)}")
        except metadata.PackageNotFoundError:
            lines.append(f"{dist:<13s} NOT INSTALLED")
    return "\n".join(lines)


def render_artifact_error(err: Exception) -> None:
    missing = [n for n in REQUIRED_FILES + ("predictor.py",) if not (APP_DIR / n).is_file()]
    st.markdown(f"**Folder the app is looking in:**  \n`{APP_DIR}`")
    st.markdown("\n".join(f"- {'✅' if (APP_DIR / n).is_file() else '❌'} `{n}`"
                          for n in REQUIRED_FILES + ("predictor.py",)))
    if missing:
        st.error("The app could not start because some files are missing.")
        st.info("Put all the files above in the **same folder as main.py**, with exactly these names "
                "(browsers may rename duplicates to `name (1).ext`).")
    else:
        st.error("All files were found, but a model could not be loaded.")
        st.info("A model file exists but cannot be read on this machine. Most often the library versions differ from the ones "
                "used for training (compare the versions listed below with requirements.txt). If they already match, the "
                "file itself is probably not portable or was damaged in transfer — regenerate it with the notebook's "
                "Part 2b, which saves a lighter model and writes a matching requirements.txt.")
    with st.expander("Technical details", expanded=not missing):
        st.code(str(err))
        st.caption("Versions installed on this machine:")
        st.code(installed_versions())


def render_footer() -> None:
    st.markdown(
        f"""<div class="zfooter">
<div class="by">{tr['created_by']} <b>{tr['author']}</b></div>
<div class="brand">{logo(46)}<div><div class="name">{tr['project']}</div><div class="tag">{tr['tagline']}</div></div></div>
</div>""",
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------- load
try:
    predictor = load_predictor()
except Exception as err:  # noqa: BLE001 - ArtifactError or anything else: show a readable message
    render_artifact_error(err)
    render_footer()
    st.stop()


# ----------------------------------------------------------------------------- sidebar
def render_sidebar(p: PricePredictor) -> None:
    with st.sidebar:
        st.markdown(f'<div style="display:flex;justify-content:center;margin:.6rem 0 .2rem 0">{logo(90)}</div>',
                    unsafe_allow_html=True)
        st.header(tr["about"])
        n = p.n_listings
        size = f"{n:,}" if n else tr["many"]
        st.write(tr["about_text"].format(size=size))
        st.subheader(tr["quality"])
        st.caption(tr["quality_cap"])
        for c in p.categories():
            q = p.quality(c)
            if q["r2"] is None:
                continue
            st.markdown(
                f'<div class="q-name">{html.escape(category_label(c))}</div>'
                f'<div class="q-line">{tr["quality_line"].format(r2=q["r2"], mape=q["mape"], w20=q["within20"])}</div>',
                unsafe_allow_html=True,
            )
        with st.expander(tr["good"]):
            st.markdown(tr["good_text"])


render_sidebar(predictor)

# ----------------------------------------------------------------------------- header
st.title(tr["title"])
st.caption(tr["subtitle"])

cat = st.radio(tr["listing_type"], predictor.categories(), format_func=category_label,
               horizontal=True, key="listing_type")
limits = predictor.limits(cat)

# ----------------------------------------------------------------------------- inputs
with st.container(border=True):
    st.subheader(tr["location"])
    col_city, col_area, col_comp = st.columns(3)
    cities = predictor.cities(cat)
    city = col_city.selectbox(tr["city"], cities, index=default_index(cities, "Cairo"), format_func=loc_label,
                              key=f"city_{cat}")
    areas = predictor.areas(cat, city)
    area = col_area.selectbox(tr["area"], areas, format_func=loc_label, key=f"area_{cat}_{city}")
    compounds = predictor.compounds(cat, city, area) + [OTHER_COMPOUND]
    compound = col_comp.selectbox(tr["compound"], compounds, format_func=loc_label,
                                  key=f"compound_{cat}_{city}_{area}", help=tr["compound_help"])

with st.container(border=True):
    st.subheader(tr["property"])
    c1, c2 = st.columns(2)
    property_type = c1.selectbox(tr["ptype"], predictor.options(cat, "property_type"), format_func=label,
                                 key=f"ptype_{cat}")
    completion_status = c2.selectbox(tr["completion"], predictor.options(cat, "completion_status"),
                                     format_func=label, key=f"completion_{cat}")
    c3, c4 = st.columns(2)
    furnished = c3.selectbox(tr["furnishing"], predictor.options(cat, "furnished"), format_func=label,
                             key=f"furnished_{cat}")
    payment_method = c4.selectbox(tr["payment"], predictor.options(cat, "payment_method"), format_func=label,
                                  key=f"payment_{cat}")

    a_lo, a_hi = limits["area_value"]
    b_lo, b_hi = limits["bedrooms"]
    t_lo, t_hi = limits["bathrooms"]
    c5, c6, c7 = st.columns(3)
    area_m2 = c5.number_input(tr["area_m2"], min_value=20.0, max_value=a_hi, value=min(max(150.0, a_lo), a_hi),
                              step=5.0, key=f"m2_{cat}")
    bedrooms = c6.number_input(tr["bedrooms"], min_value=int(b_lo), max_value=int(b_hi),
                               value=min(max(3, int(b_lo)), int(b_hi)), step=1, key=f"beds_{cat}")
    bathrooms = c7.number_input(tr["bathrooms"], min_value=int(t_lo), max_value=int(t_hi),
                                value=min(max(2, int(t_lo)), int(t_hi)), step=1, key=f"baths_{cat}")

with st.container(border=True):
    st.subheader(tr["amenities"])
    amenities = st.multiselect(tr["amenities_q"], predictor.amenity_names, format_func=label,
                               placeholder=tr["amenities_ph"], key=f"amenities_{cat}")


# ----------------------------------------------------------------------------- predict
def collect_warnings() -> list:
    notes = []
    if area_m2 < a_lo:
        notes.append(tr["warn_small"].format(a=area_m2, lo=a_lo))
    if compound == OTHER_COMPOUND:
        notes.append(tr["warn_other"])
    return notes


def summarise(d: dict) -> str:
    where = ", ".join(x for x in (loc_label(d["compound"]) if d["compound"] != OTHER_COMPOUND else None,
                                  loc_label(d["area"]), loc_label(d["city"])) if x)
    return (f"{category_label(d['cat'])} · {label(d['ptype'])} · {d['m2']:,.0f} {'م²' if lang == 'ar' else 'm²'} · "
            f"{d['beds']} {tr['bed']} · {d['baths']} {tr['bath']} · {where}")


if st.button(tr["estimate_btn"], type="primary"):
    for note in collect_warnings():
        st.warning(note)
    try:
        with st.spinner(tr["estimating"]):
            result = predictor.predict(PropertyInput(
                category=cat, city=city, area=area, compound=compound, property_type=property_type,
                completion_status=completion_status, furnished=furnished, payment_method=payment_method,
                area_m2=float(area_m2), bedrooms=int(bedrooms), bathrooms=int(bathrooms), amenities=tuple(amenities)))
        st.session_state["last_result"] = {"estimate": result, "cat": cat, "inputs": dict(cat=cat, city=city, area=area, compound=compound, ptype=property_type,
                                                      m2=float(area_m2), beds=int(bedrooms), baths=int(bathrooms))}
    except Exception as exc:  # noqa: BLE001
        st.session_state.pop("last_result", None)
        st.error(tr["fail"].format(e=exc))


def confidence_badge(est: Estimate) -> str:
    """Cyan badge; the dot colour shows the semantic level (emerald / amber / coral)."""
    w = est.within_20_pct
    if w is None:
        return ""
    if w >= 75:
        colour, word = GREEN, tr["conf_high"]
    elif w >= 55:
        colour, word = AMBER, tr["conf_mid"]
    else:
        colour, word = RED, tr["conf_low"]
    return (f'<span class="badge"><span class="dot" style="background:{colour}"></span>'
            f'{tr["conf"]}: {word} · <span class="mono">{w:.0f}%</span></span>')


def render_result(est: Estimate, result_cat: str, summary: str) -> None:
    unit = tr["unit_rent"] if result_cat == "rent" else tr["unit_buy"]
    eyebrow = tr["eyebrow_rent"] if result_cat == "rent" else tr["eyebrow_buy"]
    st.markdown(
        f"""<div class="hero">
<div class="top"><div class="eyebrow">{eyebrow}</div>{confidence_badge(est)}</div>
<div class="price">{format_compact(est.price)}<span class="unit">{unit}</span></div>
<div class="range">{tr['range']}: <span class="mono">{format_compact(est.low)} – {format_compact(est.high)}</span> {unit}</div>
<div class="exact">≈ {est.price:,.0f} {unit}</div>
</div>""",
        unsafe_allow_html=True,
    )
    m1, m2, m3 = st.columns(3)
    m1.metric(tr["ppm"], f"{format_compact(est.price_per_m2)}", help=tr["ppm_help"])
    if est.market_price_per_m2:
        delta = (est.price_per_m2 / est.market_price_per_m2 - 1) * 100
        m2.metric(tr["median"], f"{format_compact(est.market_price_per_m2)}",
                  delta=tr["vs_median"].format(d=delta), delta_color="off")
    else:
        m2.metric(tr["median"], "n/a", help=tr["median_na"])
    if est.typical_error_pct is not None:
        m3.metric(tr["err"], f"±{est.typical_error_pct:.0f}%",
                  help=tr["err_help"].format(w=est.within_20_pct))
    st.caption(f"{tr['estimate_for']}: {html.escape(summary)}")


saved = st.session_state.get("last_result")
if saved:
    st.divider()
    render_result(saved["estimate"], saved["cat"], summarise(saved["inputs"]))

render_footer()