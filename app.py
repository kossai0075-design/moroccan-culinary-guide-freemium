import streamlit as st
import os
import json
import asyncio
import edge_tts
import requests
import hashlib
import hmac
from groq import Groq

st.set_page_config(
    page_title="Sahrawi Mint Tea AI Guide — Licensed Edition",
    page_icon="🫖",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "activated_licenses.json")

# --- API & GUMROAD CONFIG ---
api_key = None
if "GROQ_API_KEY" in st.secrets:
    api_key = st.secrets["GROQ_API_KEY"]
elif os.environ.get("GROQ_API_KEY"):
    api_key = os.environ.get("GROQ_API_KEY")

GUMROAD_PRODUCT_ID = ""
if "GUMROAD_PRODUCT_ID" in st.secrets:
    GUMROAD_PRODUCT_ID = st.secrets["GUMROAD_PRODUCT_ID"]
elif os.environ.get("GUMROAD_PRODUCT_ID"):
    GUMROAD_PRODUCT_ID = os.environ.get("GUMROAD_PRODUCT_ID")

TOKEN_SECRET = (GUMROAD_PRODUCT_ID or "sahrawi_tea_lifetime_secret_2026").encode("utf-8")

client = Groq(api_key=api_key) if api_key else None

# --- SERVER-SIDE JSON STORAGE FOR ACTIVATED KEYS ---
def load_activated_keys() -> dict:
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_activated_key(license_key: str):
    db = load_activated_keys()
    db[license_key.strip()] = True
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f)
    except Exception:
        pass

# --- PERSISTENT LIFETIME TOKEN HELPERS ---
def make_lifetime_token(license_key: str) -> str:
    clean = license_key.strip()
    sig = hmac.new(TOKEN_SECRET, clean.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{clean}:{sig}"

def is_valid_lifetime_token(token: str) -> bool:
    if not token or ":" not in token:
        return False
    clean, sig = token.rsplit(":", 1)
    expected = hmac.new(TOKEN_SECRET, clean.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return hmac.compare_digest(sig, expected)

# Auto-unlock if ?token=... is present in URL
url_token = st.query_params.get("token", "")
if not st.session_state.get("license_activated", False) and is_valid_lifetime_token(url_token):
    st.session_state["license_activated"] = True
    st.session_state["active_license_key"] = url_token.rsplit(":", 1)[0]

# --- STYLING ---
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1b4332 0%, #2d6a4f 50%, #9b2226 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
    }
    .step-card {
        background-color: #fdf8f2;
        border-left: 5px solid #d4a373;
        padding: 1.2rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        color: #2b2d42;
    }
    .step-title {
        color: #9b2226;
        font-weight: bold;
        font-size: 1.15rem;
        margin-bottom: 0.4rem;
    }
    .step-desc {
        margin-bottom: 0.9rem;
        line-height: 1.5;
    }
    .license-box {
        background-color: #fdf8f2;
        border: 2px solid #d4a373;
        padding: 2rem;
        border-radius: 15px;
        max-width: 580px;
        margin: 1.5rem auto;
        text-align: center;
        box-shadow: 0 6px 18px rgba(0,0,0,0.08);
        color: #2b2d42;
    }
    .personal-link-box {
        background-color: #e9f5db;
        border: 2px solid #718355;
        padding: 1rem 1.2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: #1b4332;
    }
    .locked-card {
        background-color: #f8f9fa;
        border: 2px dashed #adb5bd;
        padding: 2rem;
        border-radius: 12px;
        text-align: center;
        margin-top: 1rem;
    }
    .starter-badge {
        background-color: #e9c46a;
        color: #264653;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.85rem;
        display: inline-block;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

LANGUAGES = {
    "English": {
        "code": "en",
        "voice": "en-US-AndrewNeural",
        "listen_label": "Listen",
        "story_title": "📜 Cultural Heritage & Story",
        "ing_title": "🧺 Authentic Ingredients",
        "steps_title": "👨‍🍳 Step-by-Step Preparation",
        "chat_title": "💬 Ask the Sahrawi Tea Master AI",
        "chat_placeholder": "Ask anything about Sahrawi tea etiquette or traditions...",
        "upgrade_title": "🔒 Coming Soon — More Moroccan Culinary Guides",
        "upgrade_desc": "Stay tuned for Royal Seven-Vegetable Friday Couscous, Authentic Marrakchi Tanjia, and Traditional Harira Soup!",
        "lic_header": "🔑 Lifetime License Access",
        "lic_sub": "Enter your Gumroad license key below to unlock your permanent lifetime access.",
        "lic_placeholder": "Paste your Gumroad license key here (e.g. XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX)",
        "lic_btn": "Unlock Lifetime Access",
        "lic_success": "✅ License verified! Lifetime access unlocked.",
        "lic_invalid": "❌ Invalid or refunded license key. Please check your Gumroad receipt.",
        "link_title": "⭐ Save Your Personal Lifetime Link (No Key Needed Next Time!)",
        "link_desc": "Bookmark this page or copy your personal lifetime link below so you can open the app anytime without re-entering your key:"
    },
    "Français": {
        "code": "fr",
        "voice": "fr-FR-HenriNeural",
        "listen_label": "Écouter",
        "story_title": "📜 Patrimoine Culturel & Histoire",
        "ing_title": "🧺 Ingrédients Authentiques",
        "steps_title": "👨‍🍳 Préparation Étape par Étape",
        "chat_title": "💬 Demandez au Maître du Thé Sahraoui IA",
        "chat_placeholder": "Posez vos questions sur le rituel du thé sahraoui...",
        "upgrade_title": "🔒 Bientôt disponible — Autres Guides Culinaires Marocains",
        "upgrade_desc": "Restez à l'écoute pour le Couscous Royal aux 7 Légumes, la Tanjia Marrakchie et la Soupe Harira !",
        "lic_header": "🔑 Accès Licence à Vie",
        "lic_sub": "Entrez votre clé de licence Gumroad ci-dessous pour débloquer votre accès permanent à vie.",
        "lic_placeholder": "Collez votre clé de licence Gumroad ici...",
        "lic_btn": "Débloquer l'accès à vie",
        "lic_success": "✅ Licence vérifiée ! Accès à vie débloqué.",
        "lic_invalid": "❌ Clé de licence invalide ou remboursée. Vérifiez votre reçu Gumroad.",
        "link_title": "⭐ Enregistrez votre lien personnel à vie (Plus besoin de clé !)",
        "link_desc": "Ajoutez cette page à vos favoris ou copiez votre lien personnel ci-dessous pour ouvrir l'application à tout moment sans ressaisir votre clé :"
    },
    "Español": {
        "code": "es",
        "voice": "es-ES-AlvaroNeural",
        "listen_label": "Escuchar",
        "story_title": "📜 Patrimonio Cultural e Historia",
        "ing_title": "🧺 Ingredientes Auténticos",
        "steps_title": "👨‍🍳 Preparación Paso a Paso",
        "chat_title": "💬 Pregunta al Maestro del Té Saharaui IA",
        "chat_placeholder": "Pregunta sobre la ceremonia y tradición del té saharaui...",
        "upgrade_title": "🔒 Próximamente — Más Guías Culinarias Marroquíes",
        "upgrade_desc": "¡Muy pronto: Cuscús Real de 7 Verduras, Tanjia de Marrakech y Sopa Harira Tradicional!",
        "lic_header": "🔑 Acceso de Licencia de por Vida",
        "lic_sub": "Introduce tu clave de licencia de Gumroad a continuación para desbloquear tu acceso permanente de por vida.",
        "lic_placeholder": "Pega tu clave de licencia de Gumroad aquí...",
        "lic_btn": "Desbloquear acceso de por vida",
        "lic_success": "✅ ¡Licencia verificada! Acceso de por vida desbloqueado.",
        "lic_invalid": "❌ Clave de licencia inválida o reembolsada. Revisa tu recibo de Gumroad.",
        "link_title": "⭐ Guarda tu enlace personal de por vida (¡Sin volver a pedir clave!)",
        "link_desc": "Guarda esta página en favoritos o copia tu enlace personal abajo para entrar siempre directamente sin volver a escribir tu clave:"
    },
    "العربية": {
        "code": "ar",
        "voice": "ar-MA-JamalNeural",
        "listen_label": "استمع",
        "story_title": "📜 التراث الثقافي وقصة أتاي الصحراوي",
        "ing_title": "🧺 المكونات الأصيلة",
        "steps_title": "👨‍🍳 خطوات التحضير بالتفصيل",
        "chat_title": "💬 اسأل خبير أتاي الصحراوي الذكي",
        "chat_placeholder": "اسأل عن آداب وطقوس تحضير أتاي الصحراوي...",
        "upgrade_title": "🔒 قريباً — أدلة الطبخ المغربي الأصيل",
        "upgrade_desc": "ترقبوا قريباً: الكسكس الملكي بالسبع خضار، الطنجية المراكشية، والحريرة المغربية التقليدية!",
        "lic_header": "🔑 تفعيل الترخيص مدى الحياة",
        "lic_sub": "أدخل مفتاح الترخيص الخاص بك من Gumroad لفتح التطبيق مدى الحياة.",
        "lic_placeholder": "الصق مفتاح الترخيص هنا (مثال: XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX)",
        "lic_btn": "تفعيل التطبيق مدى الحياة",
        "lic_success": "✅ تم التحقق من المفتاح بنجاح! التطبيق مفعّل الآن مدى الحياة.",
        "lic_invalid": "❌ مفتاح الترخيص غير صحيح أو تم إلغاؤه. يرجى التأكد من رسالة Gumroad.",
        "link_title": "⭐ احفظ رابطك الشخصي مدى الحياة (للدخول المباشر بدون مفتاح مرة أخرى!)",
        "link_desc": "احفظ هذه الصفحة في المفضلة (Bookmark) أو انسخ رابطك الشخصي أسفله للدخول مباشرة في أي وقت بدون إدخال المفتاح مجدداً:"
    }
}

TEA_DATA = {
    "name": {
        "English": "Sahrawi Mint Tea Ceremony (Atay)",
        "Français": "Cérémonie du Thé Sahraoui (Atay)",
        "Español": "Ceremonia del Té Saharaui (Atay)",
        "العربية": "طقوس تحضير أتاي الصحراوي الأصيل"
    },
    "region": "Southern Sahara & Guelmim-Oued Noun",
    "prep_time": "20 mins",
    "image": os.path.join(BASE_DIR, "images", "sahrawi_tea.png"),
    "video_part1": os.path.join(BASE_DIR, "videos", "tea_step1_2.mp4"),
    "video_part2": os.path.join(BASE_DIR, "videos", "tea_step3_4.mp4"),
    "story": {
        "English": "In the Moroccan Sahara, preparing tea is a sacred ritual of peace, patience, and generosity governed by the three 'Jims': Jama'a (good company), Jamr (glowing embers), and Jarr (taking one's time). Three glasses are always served: the first is as gentle as life, the second as strong as love, and the third as sweet as death.",
        "Français": "Dans le Sahara marocain, la préparation du thé est un rituel sacré de paix, de patience et de générosité régi par les trois 'Jim' : Jama'a (la bonne compagnie), Jamr (les braises ardentes) et Jarr (prendre son temps). Trois verres sont toujours servis : le premier est doux comme la vie, le second fort comme l'amour, et le troisième sucré comme la mort.",
        "Español": "En el Sáhara marroquí, preparar el té es un ritual sagrado de paz, paciencia y generosidad regido por las tres 'Jims': Jama'a (buena compañía), Jamr (brasas ardientes) y Jarr (tomarse su tiempo). Siempre se sirven tres vasos: el primero es suave como la vida, el segundo fuerte como el amor y el tercero dulce como la muerte.",
        "العربية": "في الصحراء المغربية، يُعد تحضير الشاي طقساً مقدساً للسلام والصبر والكرم تحكمه الجيمات الثلاث: الجماعة، والجمر، والجرّ (التمهل). تُقدم دائماً ثلاثة كؤوس: الأول مرّ كالحياة، والثاني قوي كالحب، والثالث حلو كالموت."
    },
    "ingredients": {
        "English": ["2 tbsp Chinese Gunpowder green tea (41022)", "1 large bunch of fresh Moroccan spearmint (Nana)", "3-4 cones or cubes of pure cane sugar", "500 ml spring water", "Glowing charcoal embers"],
        "Français": ["2 c. à soupe de thé vert Gunpowder (41022)", "1 gros bouquet de menthe fraîche (Nana)", "3-4 morceaux de sucre de canne", "500 ml d'eau de source", "Braises de charbon de bois"],
        "Español": ["2 cucharadas de té verde Gunpowder (41022)", "1 manojo grande de hierbabuena fresca (Nana)", "3-4 terrones de azúcar de caña", "500 ml de agua mineral", "Brasas de carbón vegetal"],
        "العربية": ["ملعقتان كبيرتان من الشاي الأخضر (شعرة 41022)", "ربطة كبيرة من النعناع الطري", "3 إلى 4 قوالب من السكر", "500 مل من الماء العذب", "جمر الفحم المتوهج"]
    },
    "steps": {
        "English": [
            {"title": "STEP 1: Rinsing the tea", "desc": "Place the green tea in a teapot and pour a splash of boiling water over it, then quickly discard the water to wash away bitterness."},
            {"title": "STEP 2: First infusion", "desc": "Add the measured water to the pot, bring it to a rolling boil, and let the tea steep for two minutes, allowing the leaves to release their deep colour."},
            {"title": "STEP 3: Adding mint and sugar", "desc": "Stir in the fresh mint and sugar, then lift the pot high and pour a thin stream back into the pot, creating a frothy head that rises like desert sand."},
            {"title": "STEP 4: Serving the three glasses", "desc": "Pour the tea from a height into three small glasses, starting with the strongest brew and ending with the sweetest, letting the foam settle on each cup as a sign of generosity."}
        ],
        "Français": [
            {"title": "ÉTAPE 1 : Rinçage du thé", "desc": "Placez le thé vert dans la théière et versez un peu d'eau bouillante dessus, puis jetez rapidement cette eau pour éliminer l'amertume."},
            {"title": "ÉTAPE 2 : Première infusion", "desc": "Ajoutez l'eau mesurée dans la théière, portez à ébullition et laissez infuser deux minutes pour que les feuilles libèrent leur couleur profonde."},
            {"title": "ÉTAPE 3 : Ajout de la menthe et du sucre", "desc": "Incorporez la menthe fraîche et le sucre, puis levez la théière bien haut pour verser un fin filet et créer une mousse abondante comme le sable du désert."},
            {"title": "ÉTAPE 4 : Service des trois verres", "desc": "Versez le thé de haut dans trois petits verres, en commençant par le plus fort et en terminant par le plus doux, en laissant la mousse couronner chaque verre en signe de générosité."}
        ],
        "Español": [
            {"title": "PASO 1: Enjuague del té", "desc": "Coloque el té verde en la tetera y vierta un chorrito de agua hirviendo sobre él, luego deseche rápidamente el agua para eliminar el amargor."},
            {"title": "PASO 2: Primera infusión", "desc": "Agregue el agua medida a la tetera, llévela a ebullición y deje reposar el té durante dos minutos para que las hojas liberen su color profundo."},
            {"title": "PASO 3: Añadir menta y azúcar", "desc": "Incorpore la menta fresca y el azúcar, luego levante la tetera en alto y vierta un chorro fino para crear una espuma abundante como la arena del desierto."},
            {"title": "PASO 4: Servir los tres vasos", "desc": "Vierta el té desde lo alto en tres vasos pequeños, comenzando por el más fuerte y terminando por el más dulce, dejando que la espuma corone cada taza como signo de generosidad."}
        ],
        "العربية": [
            {"title": "الخطوة 1: تشليل الشاي", "desc": "ضع حبوب الشاي الأخضر في البراد واسكب عليها قليلاً من الماء المغلي، ثم تخلص من هذا الماء بسرعة لإزالة المرارة."},
            {"title": "الخطوة 2: التخمير الأول على الجمر", "desc": "أضف الماء الكافي إلى البراد واتركه يغلي برفق لمدة دقيقتين حتى تطلق أوراق الشاي لونها الذهبي العميق."},
            {"title": "الخطوة 3: إضافة النعناع والسكر والتكشاكش", "desc": "أضف النعناع الطري والسكر، ثم ارفع البراد عالياً واسكب خيطاً رفيعاً لتكوين رغوة كثيفة تعلو الكأس كرمال الصحراء."},
            {"title": "الخطوة 4: تقديم الكؤوس الثلاثة", "desc": "اسكب الشاي من الأعلى في ثلاثة كؤوس صغيرة، مع ترك الرغوة البيضاء تتوج كل كأس كرمز للكرم والترحيب الصحراوي."}
        ]
    }
}

LOCKED_DISHES = {
    "English": ["🍲 Royal Seven-Vegetable Friday Couscous (Coming Soon)", "🏺 Authentic Marrakchi Tanjia (Coming Soon)", "🥣 Traditional Moroccan Harira Soup (Coming Soon)"],
    "Français": ["🍲 Couscous Royal aux Sept Légumes (Bientôt)", "🏺 Tanjia Marrakchie Authentique (Bientôt)", "🥣 Soupe Harira Marocaine (Bientôt)"],
    "Español": ["🍲 Cuscús Real de Siete Verduras (Próximamente)", "🏺 Tanjia Auténtica de Marrakech (Próximamente)", "🥣 Sopa Harira Marroquí (Próximamente)"],
    "العربية": ["🍲 الكسكس الملكي بالسبع خضار (قريباً)", "🏺 الطنجية المراكشية الأصيلة (قريباً)", "🥣 الحريرة المغربية التقليدية (قريباً)"]
}

def verify_gumroad_license(license_key: str) -> bool:
    clean_key = license_key.strip()
    if not clean_key:
        return False

    # Owner master key support
    master_key = st.secrets.get("MASTER_TEST_KEY", "") if "MASTER_TEST_KEY" in st.secrets else ""
    if master_key and clean_key == master_key:
        return True

    # Check if already verified locally
    db = load_activated_keys()
    if clean_key in db:
        return True

    if not GUMROAD_PRODUCT_ID:
        st.error("⚠️ Developer Notice: Please set `GUMROAD_PRODUCT_ID` in Streamlit Secrets.")
        return False

    try:
        response = requests.post(
            "https://api.gumroad.com/v2/licenses/verify",
            data={
                "product_id": GUMROAD_PRODUCT_ID,
                "license_key": clean_key,
                "increment_uses_count": "false"
            },
            timeout=10
        )
        data = response.json()
        if data.get("success"):
            purchase = data.get("purchase", {})
            if purchase.get("refunded") or purchase.get("chargebacked"):
                return False
            save_activated_key(clean_key)
            return True
        return False
    except Exception as e:
        st.error(f"Connection error during verification: {e}")
        return False

async def generate_speech(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

def play_audio_button(text, voice, key, label):
    if st.button(f"🎧 {label}", key=f"btn_{key}"):
        audio_path = os.path.join(BASE_DIR, f"temp_{key}.mp3")
        try:
            asyncio.run(generate_speech(text, voice, audio_path))
            with open(audio_path, "rb") as f:
                st.audio(f.read(), format="audio/mp3", autoplay=True)
        except Exception as e:
            st.error(f"Audio error: {e}")

def render_video_with_subs(video_path, vtt_prefix, current_lang):
    if os.path.exists(video_path):
        subs_dict = {}
        for l_name, l_info in LANGUAGES.items():
            vtt_file = os.path.join(BASE_DIR, "videos", f"{vtt_prefix}_{l_info['code']}.vtt")
            if os.path.exists(vtt_file):
                subs_dict[l_name] = vtt_file

        ordered_subs = {}
        if current_lang in subs_dict:
            ordered_subs[current_lang] = subs_dict[current_lang]
        for k, v in subs_dict.items():
            if k not in ordered_subs:
                ordered_subs[k] = v

        if ordered_subs:
            st.video(video_path, subtitles=ordered_subs)
        else:
            st.video(video_path)
    else:
        st.info(f"🎥 Place your video at `{video_path}` to display it here.")

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("<span class='starter-badge'>🫖 OFFICIAL EDITION</span>", unsafe_allow_html=True)
    st.title("🇲🇦 Sahrawi Tea Guide")
    selected_lang = st.selectbox("🌍 Choose Language / اختر اللغة", list(LANGUAGES.keys()))
    st.divider()

    if st.session_state.get("license_activated", False):
        menu_options = [f"✅ {TEA_DATA['name'][selected_lang]}"] + LOCKED_DISHES[selected_lang]
        selected_menu = st.radio("🍽️ Menu / القائمة:", menu_options)
        st.divider()
        st.success("🔓 Lifetime License Active")
    else:
        st.info("🔒 Locked — Enter your Gumroad license key to unlock.")
        selected_menu = None

    st.caption("💡 Switch languages anytime to translate text, voice narration, and video subtitles (CC).")

lang_cfg = LANGUAGES[selected_lang]
voice_name = lang_cfg["voice"]

st.markdown("""
<div class="main-header">
    <h1>🫖 Sahrawi Mint Tea AI Guide</h1>
    <p>Authentic Desert Traditions, Step-by-Step Video & Interactive Voice Hospitality Experience</p>
</div>
""", unsafe_allow_html=True)

# --- LICENSE GATE ---
if not st.session_state.get("license_activated", False):
    st.markdown(f"""
    <div class="license-box">
        <h2>{lang_cfg['lic_header']}</h2>
        <p style="color:#495057; margin-bottom:1.2rem;">{lang_cfg['lic_sub']}</p>
    </div>
    """, unsafe_allow_html=True)

    col_spacer1, col_form, col_spacer2 = st.columns([1, 2, 1])
    with col_form:
        entered_key = st.text_input("License Key:", placeholder=lang_cfg["lic_placeholder"], label_visibility="collapsed")
        if st.button(lang_cfg["lic_btn"], use_container_width=True, type="primary"):
            with st.spinner("Verifying license key..."):
                if verify_gumroad_license(entered_key):
                    token = make_lifetime_token(entered_key)
                    st.session_state["license_activated"] = True
                    st.session_state["active_license_key"] = entered_key.strip()
                    st.query_params["token"] = token
                    st.success(lang_cfg["lic_success"])
                    st.rerun()
                else:
                    st.error(lang_cfg["lic_invalid"])
    st.stop()

# Keep ?token=... in URL so bookmarking or reloading keeps the user unlocked forever
active_token = make_lifetime_token(st.session_state.get("active_license_key", ""))
if is_valid_lifetime_token(active_token) and st.query_params.get("token", "") != active_token:
    st.query_params["token"] = active_token

# Show clear personal lifetime link banner
st.markdown(f"""
<div class="personal-link-box">
    <strong>{lang_cfg['link_title']}</strong><br>
    <span style="font-size:0.95rem;">{lang_cfg['link_desc']}</span><br>
    <code style="display:inline-block; margin-top:6px; padding:4px 8px; background:#ffffff; border-radius:6px; color:#1b4332;">?token={active_token}</code>
</div>
""", unsafe_allow_html=True)

# --- UNLOCKED CONTENT ---
if selected_menu and selected_menu.startswith("✅"):
    st.header(TEA_DATA["name"][selected_lang])
    col_meta1, col_meta2 = st.columns(2)
    with col_meta1:
        st.markdown(f"**📍 Origin:** {TEA_DATA['region']}")
    with col_meta2:
        st.markdown(f"**⏱️ Preparation Time:** {TEA_DATA['prep_time']}")

    col_img, col_story = st.columns([1, 1.3])
    with col_img:
        if os.path.exists(TEA_DATA["image"]):
            st.image(TEA_DATA["image"], use_container_width=True)
        else:
            st.warning(f"Image placeholder: {TEA_DATA['image']}")

    with col_story:
        st.subheader(lang_cfg["story_title"])
        st.write(TEA_DATA["story"][selected_lang])
        play_audio_button(TEA_DATA["story"][selected_lang], voice_name, f"tea_story_{lang_cfg['code']}", lang_cfg["listen_label"])

    st.divider()

    col_ing, col_steps = st.columns([1, 2])
    with col_ing:
        st.subheader(lang_cfg["ing_title"])
        for item in TEA_DATA["ingredients"][selected_lang]:
            st.markdown(f"- {item}")

    with col_steps:
        st.subheader(lang_cfg["steps_title"])
        steps_list = TEA_DATA["steps"][selected_lang]

        # GROUP 1: STEP 1 & STEP 2 + VIDEO 1
        st.markdown(f"""
        <div class="step-card">
            <div class="step-title">{steps_list[0]['title']}</div>
            <div class="step-desc">{steps_list[0]['desc']}</div>
            <div class="step-title">{steps_list[1]['title']}</div>
            <div class="step-desc" style="margin-bottom:0;">{steps_list[1]['desc']}</div>
        </div>
        """, unsafe_allow_html=True)

        combined_text_1 = f"{steps_list[0]['title']}. {steps_list[0]['desc']} {steps_list[1]['title']}. {steps_list[1]['desc']}"
        play_audio_button(combined_text_1, voice_name, f"tea_steps_1_2_{lang_cfg['code']}", f"{lang_cfg['listen_label']} (1 & 2)")
        render_video_with_subs(TEA_DATA["video_part1"], "tea_step1_2", selected_lang)

        st.markdown("<br>", unsafe_allow_html=True)

        # GROUP 2: STEP 3 & STEP 4 + VIDEO 2
        st.markdown(f"""
        <div class="step-card">
            <div class="step-title">{steps_list[2]['title']}</div>
            <div class="step-desc">{steps_list[2]['desc']}</div>
            <div class="step-title">{steps_list[3]['title']}</div>
            <div class="step-desc" style="margin-bottom:0;">{steps_list[3]['desc']}</div>
        </div>
        """, unsafe_allow_html=True)

        combined_text_2 = f"{steps_list[2]['title']}. {steps_list[2]['desc']} {steps_list[3]['title']}. {steps_list[3]['desc']}"
        play_audio_button(combined_text_2, voice_name, f"tea_steps_3_4_{lang_cfg['code']}", f"{lang_cfg['listen_label']} (3 & 4)")
        render_video_with_subs(TEA_DATA["video_part2"], "tea_step3_4", selected_lang)

    st.divider()
    st.subheader(lang_cfg["chat_title"])
    user_prompt = st.chat_input(lang_cfg["chat_placeholder"])
    if user_prompt:
        with st.chat_message("user"):
            st.write(user_prompt)
        with st.chat_message("assistant"):
            if not client:
                st.warning("⚠️ Please configure `GROQ_API_KEY` in Streamlit Secrets to activate the live AI Tea Master.")
            else:
                with st.spinner("Brewing answer..."):
                    try:
                        chat_completion = client.chat.completions.create(
                            messages=[
                                {"role": "system", "content": f"You are a warm Moroccan Sahrawi tea master. Answer clearly and concisely in {selected_lang}."},
                                {"role": "user", "content": user_prompt}
                            ],
                            model="llama-3.3-70b-versatile",
                            temperature=0.6,
                            max_tokens=350
                        )
                        reply = chat_completion.choices[0].message.content
                        st.write(reply)
                        play_audio_button(reply, voice_name, f"ai_reply_{lang_cfg['code']}", lang_cfg["listen_label"])
                    except Exception as e:
                        st.error(f"AI Error: {e}")
else:
    st.markdown(f"""
    <div class="locked-card">
        <h2>{lang_cfg['upgrade_title']}</h2>
        <p style="font-size:1.1rem; color:#495057; margin: 1rem 0;">{lang_cfg['upgrade_desc']}</p>
    </div>
    """, unsafe_allow_html=True)
