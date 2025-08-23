import streamlit as st
import cohere
import speech_recognition as sr
import PyPDF2
from gtts import gTTS
import os
import uuid
import base64

cohere_api_key = "--------" co_client = cohere.Client(cohere_api_key)

st.set_page_config(page_title="AI Interview Practice Bot", layout="centered")
st.title("🤖 AI Interview Practice Bot")

category = st.selectbox("Choose Interview Type:", ["HR", "Technical", "Behavioral", "Custom"])

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

resume = st.file_uploader("📄 Upload your resume (PDF or TXT):", type=["pdf", "txt"])
resume_text = ""

if resume:
    if resume.name.endswith('.pdf'):
        reader = PyPDF2.PdfReader(resume)
        resume_text = "".join(page.extract_text() for page in reader.pages if page.extract_text())
    else:
        resume_text = resume.read().decode()

if st.button("🧠 Ask Me a Question"):
    if resume_text:
        prompt = (
            f"You are an expert interviewer. Based on the resume below, ask a {category} interview question. "
            f"Only output the question. Do not include any explanation, reasoning, or extra information.\n\nResume:\n{resume_text}"
        )
    else:
        prompt = (
            f"You are an expert interviewer. Ask a {category} interview question suitable for a fresher. "
            f"Only output the question. Do not include any explanation, reasoning, or extra information."
        )

    response = co_client.chat(
        model="command-r",
        message=prompt,
        temperature=0.7
    )
    question = response.text.strip()
    st.session_state.chat_history.append({"role": "assistant", "content": question})

    tts = gTTS(text=question, lang='en')
    file_name = f"question_{uuid.uuid4().hex}.mp3"
    tts.save(file_name)

    with open(file_name, "rb") as audio_file:
        audio_bytes = audio_file.read()
        b64 = base64.b64encode(audio_bytes).decode()
        st.markdown(
            f'<audio controls autoplay><source src="data:audio/mp3;base64,{b64}" type="audio/mp3"></audio>',
            unsafe_allow_html=True
        )

    os.remove(file_name)

for msg in st.session_state.chat_history:
    if msg["role"] == "assistant":
        st.markdown(f"AI: {msg['content']}")
    elif msg["role"] == "user":
        st.markdown(f"You: {msg['content']}")

st.markdown("### 🎙 Speak or type your answer:")
user_answer = st.text_area("🗣 Your Answer:", height=150)

if st.button("🎤 Start Recording"):
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source)
            st.info("🎙 Listening... Please speak clearly.")
            audio = recognizer.listen(source, timeout=5)
            st.success("✅ Audio recorded, transcribing...")

            try:
                text = recognizer.recognize_google(audio)
                st.success(f"📝 Transcribed: {text}")
                user_answer = text
                st.session_state.chat_history.append({"role": "user", "content": text})
            except sr.UnknownValueError:
                st.error("❌ Sorry, could not understand the audio.")
            except sr.RequestError:
                st.error("❌ Failed to connect to Google's recognition service.")
    except OSError:
        st.error("❌ Microphone not found. Please ensure it's connected and working.")

if st.button("💬 Get Feedback") and user_answer.strip():
    st.session_state.chat_history.append({"role": "user", "content": user_answer})

    score_prompt = (
        f"Evaluate the following interview answer and score it out of 10 with a short explanation:\n\n'{user_answer}'"
    )
    score_response = co_client.chat(
        model="command-r",
        message=score_prompt,
        temperature=0.7
    )
    score_result = score_response.text.strip()

    st.markdown("### 🏅 Score & Rationale:")
    st.write(score_result)