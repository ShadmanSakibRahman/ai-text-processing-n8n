import os
import streamlit as st
import requests

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="AI Text Processing", page_icon=":memo:")

st.title("AI Text Processing Workflow")
st.write(
    "Submit some text (or a website URL as a bonus). The backend will send it "
    "to an n8n workflow that summarizes it, extracts 3 key points, saves "
    "everything in a Google Sheet, and emails the result back to you."
)

email = st.text_input("Your email", placeholder="student@example.com")

mode = st.radio(
    "What do you want to submit?",
    ["Text", "Website URL (bonus)"],
    horizontal=True,
)

text_input = ""
url_input = ""

if mode == "Text":
    text_input = st.text_area(
        "Enter your text",
        height=220,
        placeholder="Artificial Intelligence is transforming healthcare...",
    )
else:
    url_input = st.text_input(
        "Enter a website URL",
        placeholder="https://en.wikipedia.org/wiki/Artificial_intelligence",
    )

if st.button("Submit", type="primary"):
    if not email or "@" not in email:
        st.error("Please enter a valid email address.")
    elif mode == "Text" and not text_input.strip():
        st.error("Please enter some text.")
    elif mode == "Website URL (bonus)" and not url_input.strip():
        st.error("Please enter a URL.")
    else:
        payload = {"email": email.strip()}
        if text_input.strip():
            payload["text"] = text_input.strip()
        if url_input.strip():
            payload["url"] = url_input.strip()

        with st.spinner("Sending to backend and triggering the workflow..."):
            try:
                response = requests.post(
                    f"{BACKEND_URL}/process",
                    json=payload,
                    timeout=60,
                )
                response.raise_for_status()
                data = response.json()
                st.success(f"Workflow triggered! Session ID: {data.get('session_id')}")
                st.write(data.get("message", ""))
                st.info(
                    "The summary and key points will be emailed to you "
                    "and also saved to the Google Sheet."
                )
            except requests.HTTPError as e:
                detail = ""
                try:
                    detail = response.json().get("detail", "")
                except Exception:
                    detail = response.text
                st.error(f"Backend returned an error: {detail or e}")
            except Exception as e:
                st.error(f"Could not reach the backend: {e}")

st.divider()
st.caption(
    "Backend URL: " + BACKEND_URL + "  |  "
    "Set BACKEND_URL as an environment variable to point at a different host."
)
