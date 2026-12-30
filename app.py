
import streamlit as st
import streamlit.components.v1 as components
import html

from assistant_core import (
    init_db,
    add_task,
    list_tasks,
    complete_task,
    add_note,
    list_notes,
    add_expense,
    list_expenses,
    parse_and_execute,
    get_summary,
    delete_task
)

from voice_engine import transcribe_audio, speak_text


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="SAYUDA AI | Personal Assistant",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "chat_history": [],
    "latest_turn": None,
    "latest_response": "",
    "voice_language": "Marathi",
    "active_page": "AI Chat",
    "voice_widget_version": 0,
    "voice_error": None,
    "scroll_latest": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# BLACK GOLD DESIGN
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --gold: #D4AF37;
    --light-gold: #F5D76E;
    --black: #080808;
    --panel: #151515;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 80% 0%, #251D0C 0%, transparent 38%),
        #080808;
    color: #F5F5F5;
}

.block-container {
    max-width: 1150px;
    padding-top: 1.4rem;
    padding-bottom: 5rem;
}

[data-testid="stSidebar"] {
    background: #101010;
    border-right: 1px solid #342A16;
}

[data-testid="stSidebar"] * {
    color: #EEEEEE;
}

.brand {
    font-size: 28px;
    font-weight: 800;
    letter-spacing: -1px;
}

.brand span {
    color: var(--gold);
}

.brand-sub {
    font-size: 10px;
    color: #A98A39;
    letter-spacing: 3px;
    margin-top: 4px;
}

.top-header {
    border-bottom: 1px solid #302719;
    padding-bottom: 16px;
    margin-bottom: 28px;
}

.ready-status {
    display: inline-block;
    border: 1px solid #655020;
    color: #F5D76E;
    background: #211B0D;
    border-radius: 30px;
    padding: 8px 14px;
    font-size: 11px;
    letter-spacing: 1px;
}

.section-heading {
    color: #E9CC70;
    font-size: 17px;
    font-weight: 800;
    margin-bottom: 13px;
}

.voice-panel {
    background: linear-gradient(145deg, #19160F, #111111);
    border: 1px solid #51421E;
    border-radius: 15px;
    padding: 16px;
    margin-bottom: 25px;
}

.latest-heading {
    color: #F5D76E;
    font-size: 18px;
    font-weight: 800;
    margin-top: 20px;
    margin-bottom: 15px;
}

.question-card {
    background: #1B1B1B;
    border: 1px solid #51421E;
    border-radius: 14px;
    padding: 17px;
    margin-bottom: 12px;
}

.answer-card {
    background: linear-gradient(145deg, #17150F, #111111);
    border: 1px solid #80652C;
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 20px;
}

.user-label {
    color: #E7C75D;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
    margin-bottom: 9px;
}

.ai-label {
    color: #F5D76E;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
    margin-bottom: 9px;
}

.chat-text {
    color: #F3F3F3;
    font-size: 15px;
    line-height: 1.8;
    overflow-wrap: anywhere;
}

.suggestion {
    background: #17140E;
    border: 1px solid #51421E;
    border-radius: 14px;
    padding: 17px;
    min-height: 105px;
}

.suggestion-title {
    color: #F5D76E;
    font-weight: 700;
    font-size: 14px;
}

.suggestion-desc {
    color: #AAAAAA;
    font-size: 12px;
    margin-top: 8px;
}

[data-testid="stChatInput"] {
    background: #22201B !important;
    border: 1px solid #80652C !important;
    border-radius: 16px !important;
}

[data-testid="stChatInput"] textarea {
    color: white !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #AAAAAA !important;
}

[data-testid="stChatInput"] button {
    color: #F5D76E !important;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(110deg, #A98220, #F0D36B);
    color: #111111 !important;
    border: none;
    border-radius: 11px;
    font-weight: 800;
    min-height: 42px;
}

div.stButton > button:hover {
    box-shadow: 0 0 18px #D4AF3750;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input,
.stSelectbox div[data-baseweb="select"] {
    background: #171717 !important;
    color: white !important;
    border: 1px solid #4C3D1D !important;
    border-radius: 10px !important;
}

.stTextInput label,
.stTextArea label,
.stNumberInput label,
.stDateInput label,
.stSelectbox label {
    color: #D9C477 !important;
}

.footer {
    color: #8C7842;
    text-align: center;
    font-size: 10px;
    letter-spacing: 2px;
    padding: 25px 0;
}

hr {
    border-color: #302719 !important;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# MESSAGE PROCESSING
# ==================================================

def process_message(message):

    message = str(message).strip()

    if not message:
        return

    try:
        with st.spinner("SAYUDA is thinking..."):
            answer = parse_and_execute(message)

    except Exception as exc:
        answer = f"Something went wrong: {exc}"

    answer = str(answer)

    st.session_state.chat_history.append({
        "role": "user",
        "content": message
    })

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": answer
    })

    # Always keep the newest question and answer together
    st.session_state.latest_turn = {
        "question": message,
        "answer": answer
    }

    st.session_state.latest_response = answer
    st.session_state.scroll_latest = True


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("""
    <div class="brand">◈ SAYUDA <span>AI</span></div>
    <div class="brand-sub">PERSONAL INTELLIGENCE</div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("### WORKSPACE")

    selected_page = st.radio(
        "Navigation",
        ["AI Chat", "Tasks", "Notes", "Expenses"],
        key="active_page",
        label_visibility="collapsed"
    )

    st.divider()

    summary = get_summary()

    st.markdown("### YOUR ACTIVITY")

    st.write(f"✓ Pending Tasks: **{summary['open_tasks']}**")
    st.write(f"▤ Saved Notes: **{summary['notes']}**")
    st.write(f"₹ Expenses: **₹{summary['expenses']:.0f}**")

    st.divider()

    st.markdown("### VOICE SETTINGS")

    st.session_state.voice_language = st.selectbox(
        "Voice language",
        ["Marathi", "English", "Hindi"],
        index=["Marathi", "English", "Hindi"].index(
            st.session_state.voice_language
        )
    )

    if st.button("＋ NEW CHAT", use_container_width=True):

        st.session_state.chat_history = []
        st.session_state.latest_turn = None
        st.session_state.latest_response = ""
        st.session_state.voice_error = None
        st.session_state.scroll_latest = False
        st.session_state.voice_widget_version += 1

        st.rerun()

    st.markdown("""
    <div style="padding-top:35px;text-align:center;
                color:#806B38;font-size:10px">
        SAYUDA AI<br>
        PREMIUM BLACK & GOLD
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# MAIN HEADER
# ==================================================

left, right = st.columns([4, 1])

with left:

    st.markdown("""
    <div class="top-header">
        <div class="brand">◈ SAYUDA <span>AI</span></div>
        <div style="color:#999;font-size:12px">
            Your intelligent personal assistant
        </div>
    </div>
    """, unsafe_allow_html=True)

with right:

    st.markdown("""
    <div style="text-align:right;padding-top:12px">
        <span class="ready-status">● READY</span>
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# AI CHAT PAGE
# ==================================================

if selected_page == "AI Chat":

    # Welcome screen

    if not st.session_state.latest_turn:

        st.markdown("""
        <div style="text-align:center;padding:35px 10px">
            <div style="font-size:38px;color:#D4AF37">✦</div>
            <h1 style="color:white;font-size:42px">
                How can I help <span style="color:#D4AF37">you?</span>
            </h1>
            <p style="color:#999">
                Speak or type anything. SAYUDA is ready to help.
            </p>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)

        with c1:
            st.markdown("""
            <div class="suggestion">
                <div class="suggestion-title">✦ Ask Anything</div>
                <div class="suggestion-desc">
                    Ask questions and explore ideas.
                </div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown("""
            <div class="suggestion">
                <div class="suggestion-title">✓ Manage Tasks</div>
                <div class="suggestion-desc">
                    Organize your daily activities.
                </div>
            </div>
            """, unsafe_allow_html=True)

        with c3:
            st.markdown("""
            <div class="suggestion">
                <div class="suggestion-title">▤ Smart Notes</div>
                <div class="suggestion-desc">
                    Save important thoughts and notes.
                </div>
            </div>
            """, unsafe_allow_html=True)

    # --------------------------------------------------
    # VOICE ASSISTANT - ALWAYS ABOVE LATEST CONVERSATION
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">🎙 Voice Assistant</div>',
        unsafe_allow_html=True
    )

    language_codes = {
        "Marathi": "mr-IN",
        "English": "en-IN",
        "Hindi": "hi-IN"
    }

    try:

        from streamlit_mic_recorder import mic_recorder

        voice_key = (
            f"sayuda_mic_{st.session_state.voice_widget_version}"
        )

        audio = mic_recorder(
            start_prompt="🎙 Start Speaking",
            stop_prompt="⏹ Stop Recording",
            key=voice_key,
            use_container_width=True
        )

        if audio and audio.get("bytes"):

            st.caption("Recording received. Press send to get your answer.")

            if st.button(
                "✦ SEND VOICE MESSAGE",
                key=f"send_voice_{st.session_state.voice_widget_version}",
                use_container_width=True
            ):

                recognized = None
                error = None

                try:

                    with st.spinner("Understanding your voice..."):

                        recognized, error = transcribe_audio(
                            audio["bytes"],
                            language_codes[
                                st.session_state.voice_language
                            ]
                        )

                    if error:

                        st.session_state.voice_error = str(error)

                    elif recognized and recognized.strip():

                        process_message(recognized)

                    else:

                        st.session_state.voice_error = (
                            "आवाज ओळखता आला नाही. पुन्हा प्रयत्न कर."
                        )

                except Exception as exc:

                    st.session_state.voice_error = str(exc)

                # Reset microphone for next recording
                st.session_state.voice_widget_version += 1

                st.rerun()

    except Exception as exc:

        st.error(f"Microphone unavailable: {exc}")

    if st.session_state.voice_error:

        st.error(st.session_state.voice_error)
        st.session_state.voice_error = None

    # --------------------------------------------------
    # LATEST CONVERSATION - DIRECTLY BELOW MICROPHONE
    # --------------------------------------------------

    st.markdown(
        '<div id="latest-conversation" class="latest-heading">'
        '✦ Latest Conversation'
        '</div>',
        unsafe_allow_html=True
    )

    if st.session_state.latest_turn:

        latest = st.session_state.latest_turn

        with st.container(border=True):

            st.markdown("""
            <div class="user-label">● YOU ASKED</div>
            """, unsafe_allow_html=True)

            st.markdown(
                f'<div class="chat-text">{html.escape(latest["question"])}</div>',
                unsafe_allow_html=True
            )

            st.markdown("<br>", unsafe_allow_html=True)

            st.markdown("""
            <div class="ai-label">✦ SAYUDA AI</div>
            """, unsafe_allow_html=True)

            st.markdown(latest["answer"])

        # Auto-scroll to the latest question and answer
        if st.session_state.scroll_latest:

            components.html(
                """
                <script>
                setTimeout(function() {
                    const doc = window.parent.document;
                    const target = doc.getElementById(
                        'latest-conversation'
                    );

                    if (target) {
                        target.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center'
                        });
                    }
                }, 400);
                </script>
                """,
                height=0
            )

            st.session_state.scroll_latest = False

        # Listen to the latest response

        with st.expander("🔊 Listen to SAYUDA's answer"):

            if st.button(
                "▶ PLAY RESPONSE",
                key="play_latest_response"
            ):
                speak_text(
    st.session_state.latest_response,
    st.session_state.voice_language
)

    else:

        with st.container(border=True):

            st.markdown(
                '<div style="color:#999;padding:25px;text-align:center">'
                'Your latest question and answer will appear here.'
                '</div>',
                unsafe_allow_html=True
            )

    # --------------------------------------------------
    # PREVIOUS CONVERSATIONS
    # --------------------------------------------------

    previous_messages = st.session_state.chat_history[:-2]

    if previous_messages:

        with st.expander("Previous Conversations"):

            for message in previous_messages:

                if message["role"] == "user":

                    st.markdown("**YOU**")
                    st.write(message["content"])

                else:

                    st.markdown("**SAYUDA AI**")
                    st.markdown(message["content"])

                st.divider()

    # --------------------------------------------------
    # CHATGPT STYLE TEXT INPUT
    # --------------------------------------------------

    typed_message = st.chat_input(
        "Message SAYUDA... Ask me anything",
        key="sayuda_message_input"
    )

    if typed_message:

        process_message(typed_message)
        st.rerun()


# ==================================================
# TASKS PAGE
# ==================================================

elif selected_page == "Tasks":

    st.markdown("## ✓ Task Manager")
    st.caption("Organize your work and stay productive.")

    with st.form("new_task_form", clear_on_submit=True):

        task_title = st.text_input(
            "Task name",
            placeholder="What do you need to do?"
        )

        due_date = st.date_input("Due date")

        submit_task = st.form_submit_button(
            "＋ CREATE TASK",
            use_container_width=True
        )

        if submit_task and task_title.strip():

            add_task(task_title.strip(), str(due_date))

            st.success("Task created successfully!")
            st.rerun()

    st.divider()

    for task in list_tasks():

        with st.container(border=True):

            st.markdown(f"**{html.escape(task['title'])}**")

            st.caption(
                f"Due date: {task['due_date'] or 'Not specified'}"
            )

            a, b = st.columns(2)

            if not task["done"]:

                if a.button(
                    "✓ Complete",
                    key=f"complete_{task['id']}"
                ):

                    complete_task(task["id"])
                    st.rerun()

            else:

                a.success("Completed")

            if b.button(
                "Delete",
                key=f"delete_{task['id']}"
            ):

                delete_task(task["id"])
                st.rerun()


# ==================================================
# NOTES PAGE
# ==================================================

elif selected_page == "Notes":

    st.markdown("## ▤ Smart Notes")
    st.caption("Your ideas, safely stored in your workspace.")

    with st.form("new_note_form", clear_on_submit=True):

        note_content = st.text_area(
            "Write your note",
            placeholder="Start writing..."
        )

        save_note = st.form_submit_button(
            "＋ SAVE NOTE",
            use_container_width=True
        )

        if save_note and note_content.strip():

            add_note(note_content.strip())

            st.success("Your note has been saved!")
            st.rerun()

    st.divider()

    for note in list_notes():

        with st.container(border=True):

            st.markdown(note["content"])
            st.caption(note["created_at"])


# ==================================================
# EXPENSES PAGE
# ==================================================

elif selected_page == "Expenses":

    st.markdown("## ₹ Expense Tracker")
    st.caption("Track your spending in one place.")

    with st.form("new_expense_form", clear_on_submit=True):

        amount = st.number_input(
            "Amount (₹)",
            min_value=1.0,
            step=10.0
        )

        category = st.selectbox(
            "Category",
            [
                "Food",
                "Travel",
                "Shopping",
                "Bills",
                "Education",
                "Other"
            ]
        )

        description = st.text_input(
            "Description",
            placeholder="What did you spend on?"
        )

        save_expense = st.form_submit_button(
            "＋ SAVE EXPENSE",
            use_container_width=True
        )

        if save_expense:

            add_expense(
                amount,
                category,
                description or category
            )

            st.success("Expense saved!")
            st.rerun()

    st.divider()

    expenses = list_expenses()

    if expenses:

        st.dataframe(
            [
                {
                    "Date": e["created_at"],
                    "Amount": f"₹{e['amount']:.2f}",
                    "Category": e["category"],
                    "Description": e["description"]
                }
                for e in expenses
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No expenses recorded yet.")


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer">
    ◈ SAYUDA AI &nbsp; | &nbsp; PREMIUM BLACK & GOLD
</div>
""", unsafe_allow_html=True)
