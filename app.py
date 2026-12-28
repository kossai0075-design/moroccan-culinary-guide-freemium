import io
import os
import re
import json
import asyncio
import streamlit as st
from openai import OpenAI
import edge_tts

# Page configuration
st.set_page_config(
    page_title="Moroccan Culinary & Tea AI Guide Developed by Prof Hicham KOSSAI at EL KENDI SCHOOL",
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
    .step-card {
        background-color: #FFFFFF;
        padding: 16px;
        border-radius: 10px;
        border: 1px solid #E6D8C8;
        border-left: 5px solid #2E7D32;
        margin-bottom: 14px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.04);
    }
    .step-badge {
        display: inline-block;
        background-color: #C1440E;
        color: white;
        padding: 3px 10px;
        border-radius: 15px;
        font-size: 0.85rem;
        font-weight: bold;
        margin-bottom: 8px;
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
if "current_recipe_data" not in st.session_state:
    st.session_state.current_recipe_data = None
if "current_dish_id" not in st.session_state:
    st.session_state.current_dish_id = None
if "current_title" not in st.session_state:
    st.session_state.current_title = None
if "step_audios" not in st.session_state:
    st.session_state.step_audios = {}
if "intro_audio" not in st.session_state:
    st.session_state.intro_audio = None

# Configuration from Secrets
api_key = st.secrets.get("GROQ_API_KEY", st.secrets.get("OPENAI_API_KEY", ""))
expected_code = st.secrets.get("ACCESS_CODE", "MARRAKECH2026")
gumroad_url = st.secrets.get("GUMROAD_URL", "https://gumroad.com")

# --- HEADER ---
st.markdown("<h1 class='main-header'>🇲🇦 Your Pocket Moroccan Chef</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-header'>Interactive Step-by-Step Moroccan Cooking Guide with Video & Natural English Voice.</p>", unsafe_allow_html=True)

# --- TOP ACCESS BAR (For Buyers & Visitors) ---
if st.session_state.authenticated:
    st.success("🌟 **VIP Full Access Unlocked!** Enjoy unlimited interactive recipes, cooking videos, and AI Chef questions.")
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
You MUST respond ONLY with a valid JSON object (no markdown fences, no extra text outside JSON) using this exact structure:
{
  "cultural_story": "A captivating 3-4 sentence story about the origin, traditions, and cultural meaning of the dish.",
  "ingredients": ["Ingredient 1 with exact measurement", "Ingredient 2", "..."],
  "steps": [
    {
      "step_number": 1,
      "step_title": "Short action title (e.g., Rinsing the Green Tea)",
      "instruction": "Clear, vivid, natural spoken-style instruction for this step (2-3 sentences)."
    }
  ],
  "pronunciation_and_tip": "How to pronounce the Moroccan name phonetically and one insider tip for tourists in Morocco."
}
Create 4 clear, logical preparation steps in the "steps" array. Keep text natural and free of symbols or emojis so it sounds great when read aloud.
"""

def clean_text_for_speech(text):
    text = re.sub(r'[^\w\s.,!?\'"-]', ' ', str(text))
    text = re.sub(r'[#*_~`|><\\/-]+', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

async def synthesize_natural_voice(text, voice="en-US-AndrewMultilingualNeural"):
    clean_speech = clean_text_for_speech(text)
    communicate = edge_tts.Communicate(clean_speech, voice)
    audio_buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_buffer.write(chunk["data"])
    audio_buffer.seek(0)
    return audio_buffer.getvalue()

def parse_json_safely(raw_text):
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)

def generate_structured_recipe(prompt_text, dish_id="custom"):
    with st.spinner("Preparing your interactive cooking guide..."):
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.6
        )
        raw_content = response.choices[0].message.content
        try:
            data = parse_json_safely(raw_content)
        except Exception:
            data = {
                "cultural_story": raw_content,
                "ingredients": [],
                "steps": [{"step_number": 1, "step_title": "Preparation", "instruction": raw_content}],
                "pronunciation_and_tip": ""
            }
        
        st.session_state.current_recipe_data = data
        st.session_state.current_dish_id = dish_id
        st.session_state.step_audios = {}
        
        intro_text = f"{data.get('cultural_story', '')}. {data.get('pronunciation_and_tip', '')}"
        st.session_state.intro_audio = asyncio.run(synthesize_natural_voice(intro_text))

def show_upgrade_prompt(reason_text):
    st.markdown(f"""
    <div class='upgrade-banner'>
        <h4>🔒 {reason_text}</h4>
        <p>Unlock <strong>Royal Friday Couscous</strong>, <strong>Marrakchi Tanjia</strong>, <strong>Traditional Harira</strong>, and <strong>unlimited AI Chef questions</strong> with step-by-step videos & voice!</p>
    </div>
    """, unsafe_allow_html=True)
    st.link_button("🛒 Get Instant VIP Access Code on Gumroad", gumroad_url, type="primary", use_container_width=True)

# --- FEATURED DISHES GALLERY (1 Free Preview + 3 VIP Locked) ---
st.subheader("✨ Featured Moroccan Classics")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# One merged 20-second video per dish in videos/<dish_id>.mp4 (e.g. videos/tea.mp4)
dishes = [
    {
        "id": "tea",
        "title": "Sahrawi Mint Tea Ceremony",
        "subtitle": "🎁 FREE PREVIEW • Desert Hospitality & The Three Glasses",
        "image": os.path.join(BASE_DIR, "images", "atay.jpeg"),
        "is_free": True,
        "prompt": "Explain the authentic Sahrawi Moroccan tea ceremony (Atay Sahraoui), the meaning of the three glasses, the high pour for foam, and 4 clear preparation steps: Step 1 rinsing green tea leaves, Step 2 adding fresh mint and sugar, Step 3 simmering over charcoal, Step 4 high pouring for foam."
    },
    {
        "id": "couscous",
        "title": "Royal Friday Couscous",
        "subtitle": "🔒 VIP • Seven-Vegetable & Lamb Tradition",
        "image": os.path.join(BASE_DIR, "images", "coscos.jpeg"),
        "is_free": False,
        "prompt": "Give the cultural story, ingredients, and 4 clear step-by-step preparation stages for traditional Moroccan Seven-Vegetable Couscous: Step 1 searing lamb with onions and spices, Step 2 simmering seven vegetables and chickpeas, Step 3 steaming and fluffing couscous grains, Step 4 plating on a traditional ceramic platter."
    },
    {
        "id": "tanjia",
        "title": "Marrakchi Tanjia",
        "subtitle": "🔒 VIP • Slow-Cooked Clay Amphora Specialty",
        "image": os.path.join(BASE_DIR, "images", "tanjiya.jpeg"),
        "is_free": False,
        "prompt": "Give the cultural story of Marrakchi Tanjia (including the Farnatchi wood-fired oven tradition), ingredients, and 4 clear preparation steps: Step 1 filling the clay amphora with beef, preserved lemon, saffron, and smen, Step 2 sealing the jar with parchment paper and twine, Step 3 slow-cooking in Farnatchi embers, Step 4 pouring the tender meat onto a serving platter."
    },
    {
        "id": "harira",
        "title": "Traditional Moroccan Harira",
        "subtitle": "🔒 VIP • Velvety Tomato, Lentil & Chickpea Soup",
        "image": os.path.join(BASE_DIR, "images", "harira.jpeg"),
        "is_free": False,
        "prompt": "Give the cultural story, ingredients, and 4 clear preparation steps for authentic Moroccan Harira soup: Step 1 simmering tomatoes, lentils, chickpeas, and fresh herbs, Step 2 thickening with tadouira and vermicelli noodles, Step 3 finishing with smen and fresh cilantro, Step 4 serving in traditional bowls with dates and Chebakia."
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
        btn_label = f"🎬 Free Taste: {dish['title']}" if dish["is_free"] else (
            f"👨‍🍳 Cook Step-by-Step: {dish['title']}" if st.session_state.authenticated else f"🔒 Unlock {dish['title']}"
        )
        
        if st.button(btn_label, key=f"btn_{idx}", use_container_width=True):
            if can_access:
                st.session_state.current_title = dish["title"]
                generate_structured_recipe(dish["prompt"], dish_id=dish["id"])
            else:
                st.session_state.current_recipe_data = None
                show_upgrade_prompt(f"{dish['title']} is part of the Full VIP Guide")

st.divider()

# --- CUSTOM TOURIST QUESTION (1 Free Question for Visitors) ---
st.subheader("💬 Ask the Moroccan Chef Anything")

if not st.session_state.authenticated:
    remaining = max(0, 1 - st.session_state.free_questions_used)
    st.caption(f"🎁 Free Preview Mode: You have **{remaining} free custom question** remaining to test the AI Chef.")

user_question = st.text_input(
    "Ask about any Moroccan dish, spice (like Ras el Hanout), or restaurant menu item:",
    placeholder="e.g., How do I make Chicken Pastilla? Or Beef Tagine with Prunes?"
)

if st.button("Generate Interactive Recipe", type="primary", use_container_width=True) and user_question.strip():
    if st.session_state.authenticated or st.session_state.free_questions_used < 1:
        if not st.session_state.authenticated:
            st.session_state.free_questions_used += 1
        st.session_state.current_title = f"Chef's Guide: {user_question.strip()}"
        generate_structured_recipe(user_question.strip(), dish_id="custom")
    else:
        st.session_state.current_recipe_data = None
        show_upgrade_prompt("You've used your free sample question!")

# --- DISPLAY INTERACTIVE OUTPUT ---
if st.session_state.current_recipe_data:
    recipe = st.session_state.current_recipe_data
    dish_id = st.session_state.current_dish_id
    
    st.divider()
    st.markdown(f"## 🍽️ {st.session_state.current_title}")
    
    # 0. Single Merged Cooking Video (20s covering Steps 1 to 4)
    single_video_path = os.path.join(BASE_DIR, "videos", f"{dish_id}.mp4")
    if os.path.exists(single_video_path):
        st.markdown("### 🎬 Watch the Full Preparation Video")
        st.video(single_video_path, autoplay=True, loop=True, muted=True)
    
    # 1. Cultural Story & Audio Intro
    st.markdown("### 📜 Cultural Story & Insider Tip")
    if st.session_state.intro_audio:
        st.audio(st.session_state.intro_audio, format="audio/mp3")
    
    story_html = f"<div class='dish-card'><p>{recipe.get('cultural_story', '')}</p>"
    if recipe.get("pronunciation_and_tip"):
        story_html += f"<p><strong>💡 Chef's Tip:</strong> {recipe.get('pronunciation_and_tip')}</p>"
    story_html += "</div>"
    st.markdown(story_html, unsafe_allow_html=True)
    
    # 2. Ingredients
    ingredients = recipe.get("ingredients", [])
    if ingredients:
        st.markdown("### 🧺 Authentic Ingredients")
        ing_cols = st.columns(2)
        for i, item in enumerate(ingredients):
            ing_cols[i % 2].markdown(f"- {item}")
    
    # 3. Interactive Step-by-Step Preparation with Individual Step Audio
    steps = recipe.get("steps", [])
    if steps:
        st.markdown("### 👨‍🍳 Step-by-Step Preparation Guide")
        for idx_step, step in enumerate(steps):
            s_num = step.get("step_number", idx_step + 1)
            s_title = step.get("step_title", f"Step {s_num}")
            s_text = step.get("instruction", "")
            
            st.markdown(f"""
            <div class='step-card'>
                <span class='step-badge'>STEP {s_num}</span>
                <h4>{s_title}</h4>
                <p>{s_text}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Step Audio Button / Player
            audio_key = f"{dish_id}_step_{s_num}"
            if audio_key not in st.session_state.step_audios:
                if st.button(f"🎧 Listen to Step {s_num}", key=f"play_{audio_key}"):
                    step_speech = f"Step {s_num}. {s_title}. {s_text}"
                    st.session_state.step_audios[audio_key] = asyncio.run(synthesize_natural_voice(step_speech))
                    st.rerun()
            else:
                st.audio(st.session_state.step_audios[audio_key], format="audio/mp3")

    if not st.session_state.authenticated:
        show_upgrade_prompt("Enjoyed the Interactive Preview? Unlock all Moroccan Classics & Unlimited Questions!")

st.markdown("---")
st.caption("© Moroccan Culinary AI Guide • Crafted for Travelers & Food Lovers")
