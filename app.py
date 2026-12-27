import io
import os
import streamlit as st
from openai import OpenAI
from gtts import gTTS

# Page configuration
st.set_page_config(
    page_title="Moroccan Culinary & Tea AI Guide Developed by Professor Hicham KOSSAI",
    page_icon="🍲",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #8B261D;
        font-family: 'Georgia', serif;
    }
    .sub-header {
        text-align: center;
        color: #4A4A4A;
        font-size: 1.05rem;
        margin-bottom: 1.2rem;
    }
    .dish-card {
        background-color: #FAF6F0;
        padding: 18px;
        border-radius: 10px;
        border-left: 5px solid #C1440E;
        margin-bottom: 15px;
        color: #1F1F1F;
    }
    .upgrade-banner {
        background-color: #FFF3E0;
        border: 2px dashed #C1440E;
        padding: 16px;
        border-radius: 10px;
        text-align: center;
        margin-top: 15px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# Session states initialization
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "free_questions_used" not in st.session_state:
    st.session_state.free_questions_used = 0
if "current_answer" not in st.session_state:
    st.session_state.current_answer = None
if "current_audio" not in st.session_state:
    st.session_state.current_audio = None
if "current_title" not in st.session_state:
    st.session_state.current_title = None

# Configuration from Secrets
api_key = st.secrets.get("GROQ_API_KEY", st.secrets.get("OPENAI_API_KEY", ""))
expected_code = st.secrets.get("ACCESS_CODE", "MARRAKECH2026")
gumroad_url = st.secrets.get("GUMROAD_URL", "https://gumroad.com")

# --- HEADER ---
st.markdown("<h1 class='main-header'>🇲🇦 Your Pocket Moroccan Chef</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-header'>Explore authentic Moroccan dishes, cultural stories, and English audio recipes.</p>", unsafe_allow_html=True)

# --- TOP ACCESS BAR (For Buyers & Visitors) ---
if st.session_state.authenticated:
    st.success("🌟 **VIP Full Access Unlocked!** Enjoy unlimited dishes, recipes, and AI Chef questions.")
else:
    with st.expander("🔑 Already bought the Full Guide on Gumroad? Enter Access Code here"):
        col_code, col_btn = st.columns([3, 1])
        with col_code:
            code_input = st.text_input("Access Code:", type="password", label_visibility="collapsed", placeholder="Enter your Gumroad Access Code...")
        with col_btn:
            if st.button("Unlock VIP", use_container_width=True):
                if code_input.strip() == expected_code:
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid code.")

if not api_key:
    st.warning("⚠️ API key is not configured yet. Please add GROQ_API_KEY (or OPENAI_API_KEY) in Streamlit Secrets.")
    st.stop()

# Connect to Groq using OpenAI-compatible client
client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=api_key
)

SYSTEM_PROMPT = """
You are a warm, knowledgeable Moroccan master chef and cultural storyteller speaking to foreign tourists in clear, engaging English.
When asked about a Moroccan dish or drink (such as Couscous, Marrakchi Tanjia, Harira, or Sahrawi Mint Tea):
1. Start with a brief, captivating cultural story behind the dish (traditions, origin, and how locals enjoy it).
2. List the key authentic ingredients clearly.
3. Provide a clear, step-by-step preparation method easy to follow.
4. Include a quick pronunciation tip for the Moroccan name and one insider tip for tourists ordering or tasting it in Morocco.
Keep the tone friendly, vivid, and structured so it sounds great both when read and when spoken aloud via text-to-speech.
"""

def generate_response_and_audio(prompt_text):
    with st.spinner("Preparing your recipe, cultural story & English audio guide..."):
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.7
        )
        answer = response.choices[0].message.content
        clean_speech = answer.replace("#", "").replace("*", "")
        tts = gTTS(text=clean_speech, lang="en", slow=False)
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        return answer, audio_buffer

def show_upgrade_prompt(reason_text):
    st.markdown(f"""
    <div class='upgrade-banner'>
        <h4>🔒 {reason_text}</h4>
        <p>Unlock <strong>Royal Friday Couscous</strong>, <strong>Marrakchi Tanjia</strong>, <strong>Traditional Harira</strong>, and <strong>unlimited AI Chef questions</strong> with English audio narration!</p>
    </div>
    """, unsafe_allow_html=True)
    st.link_button("🛒 Get Instant VIP Access Code on Gumroad", gumroad_url, type="primary", use_container_width=True)

# --- FEATURED DISHES GALLERY (1 Free Preview + 3 VIP Locked) ---
st.subheader("✨ Featured Moroccan Classics")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

dishes = [
    {
        "title": "Sahrawi Mint Tea Ceremony",
        "subtitle": "🎁 FREE PREVIEW • Desert Hospitality & The Three Glasses",
        "image": os.path.join(BASE_DIR, "images", "atay.jpeg"),
        "is_free": True,
        "prompt": "Explain the authentic Sahrawi Moroccan tea ceremony (Atay Sahraoui), the meaning of the three glasses, the high pour for foam, and step-by-step preparation."
    },
    {
        "title": "Royal Friday Couscous",
        "subtitle": "🔒 VIP • Seven-Vegetable & Lamb Tradition",
        "image": os.path.join(BASE_DIR, "images", "coscos.jpeg"),
        "is_free": False,
        "prompt": "Tell me the full cultural story, ingredients, and step-by-step recipe for traditional Moroccan Seven-Vegetable Couscous."
    },
    {
        "title": "Marrakchi Tanjia",
        "subtitle": "🔒 VIP • Slow-Cooked Clay Amphora Specialty",
        "image": os.path.join(BASE_DIR, "images", "tanjiya.jpeg"),
        "is_free": False,
        "prompt": "Tell me the full cultural story of Marrakchi Tanjia (including the Farnatchi wood-fired oven tradition), ingredients, and step-by-step recipe."
    },
    {
        "title": "Traditional Moroccan Harira",
        "subtitle": "🔒 VIP • Velvety Tomato, Lentil & Chickpea Soup",
        "image": os.path.join(BASE_DIR, "images", "harira.jpeg"),
        "is_free": False,
        "prompt": "Tell me the full cultural story, ingredients, and step-by-step recipe for authentic Moroccan Harira soup and how it is served with dates and Chebakia."
    }
]

col1, col2 = st.columns(2)
for idx, dish in enumerate(dishes):
    target_col = col1 if idx % 2 == 0 else col2
    with target_col:
        if os.path.exists(dish["image"]):
            st.image(dish["image"], use_container_width=True)
        st.markdown(f"**{dish['title']}**  \n_{dish['subtitle']}_")
        
        can_access = dish["is_free"] or st.session_state.authenticated
        btn_label = f"🎧 Free Taste: {dish['title']}" if dish["is_free"] else (
            f"📖 Read & Listen: {dish['title']}" if st.session_state.authenticated else f"🔒 Unlock {dish['title']}"
        )
        
        if st.button(btn_label, key=f"btn_{idx}", use_container_width=True):
            if can_access:
                ans, aud = generate_response_and_audio(dish["prompt"])
                st.session_state.current_title = dish["title"]
                st.session_state.current_answer = ans
                st.session_state.current_audio = aud
            else:
                st.session_state.current_answer = None
                show_upgrade_prompt(f"{dish['title']} is part of the Full VIP Guide")

st.divider()

# --- CUSTOM TOURIST QUESTION (1 Free Question for Visitors) ---
st.subheader("💬 Ask the Moroccan Chef Anything")

if not st.session_state.authenticated:
    remaining = max(0, 1 - st.session_state.free_questions_used)
    st.caption(f"🎁 Free Preview Mode: You have **{remaining} free custom question** remaining to test the AI Chef.")

user_question = st.text_input(
    "Ask about any Moroccan dish, spice (like Ras el Hanout), or restaurant menu item:",
    placeholder="e.g., What is Pastilla? Or how do I order vegetarian food in Marrakech?"
)

if st.button("Ask & Generate Audio Guide", type="primary", use_container_width=True) and user_question.strip():
    if st.session_state.authenticated or st.session_state.free_questions_used < 1:
        if not st.session_state.authenticated:
            st.session_state.free_questions_used += 1
        ans, aud = generate_response_and_audio(user_question.strip())
        st.session_state.current_title = f"Chef's Answer: {user_question.strip()}"
        st.session_state.current_answer = ans
        st.session_state.current_audio = aud
    else:
        st.session_state.current_answer = None
        show_upgrade_prompt("You've used your free sample question!")

# --- DISPLAY OUTPUT ---
if st.session_state.current_answer:
    st.divider()
    st.markdown(f"## 🍽️ {st.session_state.current_title}")
    
    st.markdown("### 🎧 Listen to the Audio Guide (English)")
    st.audio(st.session_state.current_audio, format="audio/mp3")
    
    st.markdown("### 📖 Written Recipe & Cultural Story")
    st.markdown(f"<div class='dish-card'>{st.session_state.current_answer}</div>", unsafe_allow_html=True)
    
    if not st.session_state.authenticated:
        show_upgrade_prompt("Enjoyed the Free Preview? Unlock all Moroccan Classics & Unlimited Questions!")

st.markdown("---")
st.caption("© Moroccan Culinary AI Guide • Crafted for Travelers & Food Lovers")
