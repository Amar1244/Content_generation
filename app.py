import streamlit as st
from groq import Groq
import os
import json
from dotenv import load_dotenv

# ==============================
# LOAD ENV
# ==============================
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("❌ GROQ_API_KEY not found in .env file")
    st.stop()

# ==============================
# INIT GROQ CLIENT
# ==============================
client = Groq(api_key=GROQ_API_KEY)

# ==============================
# FIX SUBTEXT (10 WORDS)
# ==============================
def fix_subtext_length(text):
    words = text.split()

    if len(words) > 10:
        return " ".join(words[:10])
    elif len(words) < 10:
        return " ".join(words)  # no padding

    return text

# ==============================
# FIX META (50 WORDS CLEAN)
# ==============================
def fix_meta_length(text, target=50):
    words = text.split()

    if len(words) > target:
        return " ".join(words[:target])

    return text  # no dots, no padding

# ==============================
# SAFE JSON PARSER
# ==============================
def safe_parse_json(content):
    try:
        return json.loads(content)
    except:
        return {
            "hook": "Parsing error",
            "subtext": content,
            "cta": [],
            "meta_description": ""
        }

# ==============================
# LLM FUNCTION (UPDATED)
# ==============================
def generate_content(voc_line, tone):
    prompt = f"""
    You are a high-converting ad copywriter.

    Convert this VOC into ad content.

    VOC: "{voc_line}"
    Tone: {tone}

    First identify user intent:
    - Fear
    - Confusion
    - Failed treatments
    - Solution seeking

    Output ONLY JSON:
    {{
        "hook": "",
        "subtext": "",
        "cta": ["", "", ""],
        "meta_description": ""
    }}

    Rules:
    - Hook: max 8 words, emotional
    - Subtext: EXACTLY 10 words
    - CTA: generate 3 variations based on intent (no generic CTA like 'Start now')
    - Meta description: around 50 words, clear and benefit-driven
    - No extra text outside JSON
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )

        content = response.choices[0].message.content
        result = safe_parse_json(content)

        # Fix lengths
        result["subtext"] = fix_subtext_length(result.get("subtext", ""))
        result["meta_description"] = fix_meta_length(result.get("meta_description", ""), 50)

        # Ensure CTA list
        if not isinstance(result.get("cta"), list):
            result["cta"] = [result.get("cta", "")]

        return result

    except Exception as e:
        return {
            "hook": "Error generating content",
            "subtext": str(e),
            "cta": [],
            "meta_description": ""
        }

# ==============================
# STREAMLIT UI
# ==============================
st.set_page_config(page_title="VOC Content Generator", layout="centered")

st.title("🧠 VOC → Ad Content Generator")
st.write("Generate Hook, Subtext (10 words), 3 CTA variations, and Meta Description.")

uploaded_file = st.file_uploader("Upload VOC file (.txt)")

if uploaded_file:
    text = uploaded_file.read().decode("utf-8")
    lines = [l.strip() for l in text.split("\n") if l.strip() != ""]

    if len(lines) == 0:
        st.warning("⚠️ No valid lines found in file.")
        st.stop()

    selected_line = st.selectbox("Select VOC Line", lines)

    tone = st.selectbox("Select Tone", ["Emotional", "Luxury", "Clinical"])

    if st.button("🚀 Generate Content"):

        with st.spinner("Generating..."):

            result = generate_content(selected_line, tone)

            st.divider()

            st.subheader("🔥 Hook")
            st.write(result.get("hook", ""))

            st.subheader("📝 Subtext (10 words)")
            st.write(result.get("subtext", ""))

            st.subheader("👉 CTA Variations")

            for i, cta in enumerate(result.get("cta", []), start=1):
                st.write(f"{i}. {cta}")

            st.subheader("📢 Meta Description (50 words)")
            st.write(result.get("meta_description", ""))