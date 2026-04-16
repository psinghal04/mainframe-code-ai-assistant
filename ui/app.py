import json
import uuid
import requests
import streamlit as st
import streamlit.components.v1 as components
import os
from dotenv import load_dotenv

load_dotenv()

USER_DATA_PATH = "user_data.json"

@st.cache_data
def load_user_data():
    try:
        with open(USER_DATA_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        st.error(f"Failed to load user data: {e}")
        return []

def authenticate_user(user_id, password, users):
    for user in users:
        if user["user_id"] == user_id and user["password"] == password:
            return user
    return None

# Set page config
st.set_page_config(page_title="Mainframe Code AI Assistant", layout="wide")

# Remove default Streamlit header and padding
st.markdown(
    """
    <style>
        .css-18e3th9 { padding-top: 0rem; }
        header { visibility: hidden; }
        .block-container { padding-top: 0rem; }
    </style>
    """,
    unsafe_allow_html=True
)

# Add custom chat bubble CSS
st.markdown("""
<style>
.bubble-container {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: stretch;
}

/* User and assistant bubbles share width and layout */
.user-bubble, .assistant-bubble {
    width: 100%;
    box-sizing: border-box;
    padding: 1.1rem 1.4rem;
    border-radius: 1rem;
    display: block;
    box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    margin-bottom: 1.2rem; /* More separation between bubbles */
}

.user-bubble {
    background: #262730;
    color: #fff;
    margin-top: 0.7rem; /* extra top space for user bubble */
}

.assistant-bubble {
    background: #f3e6dd;
    color: #523a28;
    margin-top: 0.1rem;
}
</style>
""", unsafe_allow_html=True)


# Load users
users = load_user_data()

# Session initialization
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.session_id = None
    st.session_state.chat_history = []

# LOGIN FLOW
if not st.session_state.authenticated:
    st.markdown(
        """
        <style>
            .login-box {
                max-width: 400px;
                width: 100%;
                padding: 2rem;
                border: 1px solid #444;
                border-radius: 10px;
                box-shadow: 0 4px 12px rgba(255, 255, 255, 0.1);
                background-color: #111;
                color: white;
                margin: auto;
                text-align: center;
            }
        </style>
        """,
        unsafe_allow_html=True
    )


    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div>', unsafe_allow_html=True)

        # LOGO/TITLE
        st.markdown("""
            <h1 style='text-align: center; font-size: 2.5rem; margin-bottom: 1.5rem;'>Mainframe Code AI Assistant</h1>
        """, unsafe_allow_html=True)

        st.subheader("Login")
        user_id = st.text_input("User ID", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Login"):
            user = authenticate_user(user_id, password, users)
            if user:
                st.session_state.authenticated = True
                st.session_state.user = user
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.chat_history = []
                st.rerun()
            else:
                st.error("Invalid credentials.")

        st.markdown('</div>', unsafe_allow_html=True)

    st.stop()

# ✅ AUTHENTICATED SECTION

# Custom CSS to float the logout button to the top-right
st.markdown("""
    <style>
    div[data-testid="stFloatLogout"] {
        position: fixed;
        top: 15px;
        right: 30px;
        z-index: 9999;
    }
    </style>
    """, unsafe_allow_html=True
)

# Render the Logout button in a custom container
float_logout = st.container()
with float_logout:
    logout_clicked = st.button("Logout", key="logout_button", help="Log out of your session")

float_logout.markdown(
    '<div data-testid="stFloatLogout"></div>',
    unsafe_allow_html=True
)

if logout_clicked:
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.session_id = None
    st.session_state.chat_history = []
    st.session_state.chat_input = ""
    st.rerun()

model_service = os.getenv("MODEL_SERVICE", "Not set")
model_name = os.getenv("MODEL_NAME", "Not set")
st.markdown(
    f"""
    <div>
        <b>Model Service:</b> {model_service} <br>
        <b>Model Name:</b> {model_name}
    </div>
    """,
    unsafe_allow_html=True
)

st.title("Mainframe Code AI Assistant")

# Chat input session state (init post-login only)
if "chat_input" not in st.session_state:
    st.session_state.chat_input = ""

# Chat header
st.subheader(f"Chat with Mainframe Code AI Assistant (User: {st.session_state.user['first_name']})")

# Display chat history with bubble styling
for i, (q, a) in enumerate(st.session_state.chat_history):
    st.markdown(
        f"<div class='bubble-container'><div class='user-bubble'><strong>You:</strong> {q}</div></div>",
        unsafe_allow_html=True
    )
    st.markdown(
        f"<div class='bubble-container'><div class='assistant-bubble'><strong>Assistant:</strong> {a}</div></div>",
        unsafe_allow_html=True
    )
    if i == len(st.session_state.chat_history) - 1:
        st.markdown('<div id="last-chat"></div>', unsafe_allow_html=True)

# JavaScript to auto-scroll and focus input
components.html(
    """
    <script>
        window.addEventListener("load", function() {
            const lastChat = window.parent.document.querySelector('#last-chat');
            if (lastChat) {
                lastChat.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
            const input = window.parent.document.querySelector('input[data-testid="stTextInput"]');
            if (input) {
                input.focus();
            }
        });
    </script>
    """,
    height=0,
)

# Clear the input before the input widget renders, if flagged
if st.session_state.get("clear_input", False):
    st.session_state.chat_input = ""
    st.session_state.clear_input = False

# Chat input form (Enter to submit)
with st.form("chat_form", clear_on_submit=False):
    user_input = st.text_input("Your question:", key="chat_input")
    submitted = st.form_submit_button("Send")

if submitted and user_input.strip():
    with st.spinner("Assistant is thinking..."):
        try:
            response = requests.get(
                "http://api:8000/query",
                params={
                    "q": user_input.strip(),
                    "userFirstName": st.session_state.user["first_name"],
                    "userLastName": st.session_state.user["last_name"],
                    "session": st.session_state.session_id
                },
                timeout=300
            )
            if response.status_code == 200:
                answer = response.json().get("response", "")
                st.session_state.chat_history.append((user_input, answer))
            else:
                st.session_state.chat_history.append((user_input, "Error: Unable to get response."))
        except Exception as e:
            st.session_state.chat_history.append((user_input, f"Error: {e}"))
    # Set flag to clear input on next run
    st.session_state.clear_input = True
    st.rerun()



