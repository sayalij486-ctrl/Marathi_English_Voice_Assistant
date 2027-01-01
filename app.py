
import streamlit as st
import html
import os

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


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="SAYUDA AI | Personal Assistant",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "chat_history": [],
    "latest_turn": None,
    "latest_response": "",
    "nav_page": "Home",
    "voice_widget_version": 0,
    "voice_error": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# NAVIGATION
# ==========================================

def go_to_page(page):
    st.session_state.nav_page = page


def new_chat():
    st.session_state.chat_history = []
    st.session_state.latest_turn = None
    st.session_state.latest_response = ""
    st.session_state.voice_error = None
    st.session_state.voice_widget_version += 1
    st.session_state.nav_page = "AI Chat"


# ==========================================
# MESSAGE PROCESSING
# ==========================================

def process_message(message):

    message = str(message).strip()

    if not message:
        return

    try:
        with st.spinner("SAYUDA is thinking..."):

            answer = parse_and_execute(
                message,
                chat_history=st.session_state.chat_history
            )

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

    st.session_state.chat_history = (
        st.session_state.chat_history[-20:]
    )

    st.session_state.latest_turn = {
        "question": message,
        "answer": answer
    }

    st.session_state.latest_response = answer


# ==========================================
# PREMIUM BLACK AND GOLD THEME
# ==========================================

st.markdown("""
<style>

.stApp {
    background:
        radial-gradient(
            circle at top right,
            #251D0C 0%,
            #080808 42%
        );
    color: #F5F5F5;
}

[data-testid="stSidebar"] {
    background-color: #101010;
    border-right: 1px solid #40331A;
}

[data-testid="stSidebar"] * {
    color: #F5F5F5;
}

h1, h2, h3 {
    color: #F5D76E !important;
}

.stCaption {
    color: #AFAFAF;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(
        110deg,
        #A98220,
        #F5D76E
    );
    color: #111111 !important;
    border: none;
    border-radius: 11px;
    font-weight: 800;
    min-height: 43px;
}

div.stButton > button:hover {
    border: 1px solid #F5D76E;
    box-shadow: 0 0 15px #D4AF3740;
}

div[data-testid="stMetric"] {
    background-color: #17140E;
    border: 1px solid #51421E;
    padding: 18px;
    border-radius: 14px;
}

div[data-testid="stMetricLabel"] {
    color: #D4AF37;
}

div[data-testid="stMetricValue"] {
    color: #F5D76E;
}

div[data-testid="stExpander"] {
    background-color: #151515;
    border: 1px solid #51421E;
    border-radius: 12px;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #14120E;
    border-color: #51421E;
    border-radius: 14px;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background-color: #171717;
    color: white;
}

hr {
    border-color: #40331A;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    logo_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "sayuda_logo.png"
    )

    if os.path.exists(logo_path):
        st.image(
            logo_path,
            use_container_width=True
        )
    else:
        st.title("✦ SAYUDA AI")

    st.caption("✦ PREMIUM PERSONAL AI")

    st.divider()

    st.subheader("WORKSPACE")

    pages = [
        "Home",
        "AI Chat",
        "Tasks",
        "Notes",
        "Expenses"
    ]

    selected_page = st.radio(
        "Navigation",
        pages,
        key="nav_page",
        label_visibility="collapsed"
    )

    st.divider()

    summary = get_summary()

    st.subheader("YOUR ACTIVITY")

    st.write(
        f"✓ Pending Tasks: **{summary['open_tasks']}**"
    )

    st.write(
        f"▤ Saved Notes: **{summary['notes']}**"
    )

    st.write(
        f"₹ Expenses: **₹{summary['expenses']:.0f}**"
    )

    st.divider()

    st.button(
        "＋ NEW CHAT",
        use_container_width=True,
        on_click=new_chat
    )

    st.divider()

    st.caption("SAYUDA AI")
    st.caption("SPEAK • LEARN • WORK • GROW")


# ==========================================
# MAIN HEADER
# ==========================================

st.title("✦ SAYUDA AI")

st.caption("YOUR INTELLIGENT PERSONAL ASSISTANT")

st.divider()


# ==========================================
# HOME DASHBOARD
# ==========================================

if selected_page == "Home":

    st.caption("✦ YOUR PERSONAL AI WORKSPACE")

    st.title("Welcome to SAYUDA AI")

    st.subheader(
        "One assistant. Endless possibilities."
    )

    st.write(
        "Your smart companion to speak, learn, "
        "organize and grow every day."
    )

    st.divider()

    st.subheader("Explore Your Workspace")

    col1, col2 = st.columns(2, gap="large")

    with col1:

        with st.container(border=True):

            st.subheader("✦ AI Intelligence")

            st.write(
                "Ask questions, explore ideas and "
                "get intelligent answers."
            )

            st.button(
                "OPEN AI CHAT →",
                key="home_chat",
                use_container_width=True,
                on_click=go_to_page,
                args=("AI Chat",)
            )

        with st.container(border=True):

            st.subheader("▤ Smart Notes")

            st.write(
                "Keep your important ideas and "
                "information organized."
            )

            st.button(
                "OPEN NOTES →",
                key="home_notes",
                use_container_width=True,
                on_click=go_to_page,
                args=("Notes",)
            )

    with col2:

        with st.container(border=True):

            st.subheader("✓ Task Manager")

            st.write(
                "Plan your daily work and track "
                "your completed activities."
            )

            st.button(
                "OPEN TASKS →",
                key="home_tasks",
                use_container_width=True,
                on_click=go_to_page,
                args=("Tasks",)
            )

        with st.container(border=True):

            st.subheader("₹ Expense Tracker")

            st.write(
                "Record your spending and monitor "
                "your expenses."
            )

            st.button(
                "OPEN EXPENSES →",
                key="home_expenses",
                use_container_width=True,
                on_click=go_to_page,
                args=("Expenses",)
            )

    st.divider()

    st.subheader("Your Activity Overview")

    a, b, c = st.columns(3)

    with a:
        st.metric(
            "Pending Tasks",
            summary["open_tasks"]
        )

    with b:
        st.metric(
            "Saved Notes",
            summary["notes"]
        )

    with c:
        st.metric(
            "Total Expenses",
            f"₹{summary['expenses']:.0f}"
        )

    st.button(
        "✦ START YOUR AI EXPERIENCE",
        key="home_start",
        use_container_width=True,
        on_click=go_to_page,
        args=("AI Chat",)
    )


# ==========================================
# AI CHAT PAGE
# ==========================================

elif selected_page == "AI Chat":

    st.title("✦ AI Chat")

    st.write(
        "Ask anything in Marathi, English or Hindi. "
        "SAYUDA will reply in the same language."
    )

    st.divider()

    st.subheader("🎙 Voice Assistant")

    try:

        from streamlit_mic_recorder import mic_recorder

        audio = mic_recorder(
            start_prompt="🎙 START SPEAKING",
            stop_prompt="⏹ STOP RECORDING",
            key=(
                f"sayuda_mic_"
                f"{st.session_state.voice_widget_version}"
            ),
            use_container_width=True
        )

        if audio and audio.get("bytes"):

            st.success("Recording received!")

            if st.button(
                "✦ SEND VOICE MESSAGE",
                key=(
                    f"send_voice_"
                    f"{st.session_state.voice_widget_version}"
                ),
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Understanding your voice..."
                    ):

                        result = transcribe_audio(
                            audio["bytes"],
                            "auto"
                        )

                    # Supports string or tuple return values
                    if isinstance(result, tuple):

                        recognized = result[0]
                        error = result[1] if len(result) > 1 else None

                    else:

                        recognized = result
                        error = None

                    if error:

                        st.session_state.voice_error = str(error)

                    elif recognized and str(recognized).strip():

                        process_message(str(recognized))

                    else:

                        st.session_state.voice_error = (
                            "Voice not recognized. Please try again."
                        )

                except Exception as exc:

                    st.session_state.voice_error = str(exc)

                st.session_state.voice_widget_version += 1
                st.rerun()

    except Exception as exc:

        st.error(f"Microphone unavailable: {exc}")

    if st.session_state.voice_error:

        st.error(st.session_state.voice_error)
        st.session_state.voice_error = None

    st.divider()

    st.subheader("✦ Latest Conversation")

    if st.session_state.latest_turn:

        latest = st.session_state.latest_turn

        with st.container(border=True):

            st.markdown("**● YOU ASKED**")

            st.write(latest["question"])

            st.divider()

            st.markdown("**✦ SAYUDA AI**")

            st.markdown(latest["answer"])

        with st.expander("🔊 Listen to SAYUDA's answer"):

            if st.button(
                "▶ PLAY RESPONSE",
                key="play_latest_response"
            ):

                try:

                    speak_text(
                        st.session_state.latest_response,
                        "auto"
                    )

                except Exception as exc:

                    st.error(f"Voice playback error: {exc}")

    else:

        st.info(
            "Your latest question and answer will appear here."
        )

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

    typed_message = st.chat_input(
        "Message SAYUDA... Ask me anything"
    )

    if typed_message:

        process_message(typed_message)
        st.rerun()


# ==========================================
# TASK MANAGER
# ==========================================

elif selected_page == "Tasks":

    st.title("✓ Task Manager")

    st.caption(
        "Plan your work. Complete your goals."
    )

    st.divider()

    with st.container(border=True):

        st.subheader("Create a New Task")

        with st.form(
            "new_task_form",
            clear_on_submit=True
        ):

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

                add_task(
                    task_title.strip(),
                    str(due_date)
                )

                st.success("Task created successfully!")
                st.rerun()

    st.divider()

    st.subheader("Your Tasks")

    tasks = list_tasks()

    if tasks:

        for task in tasks:

            with st.container(border=True):

                st.markdown(
                    f"### {html.escape(task['title'])}"
                )

                st.caption(
                    f"Due date: "
                    f"{task['due_date'] or 'Not specified'}"
                )

                a, b = st.columns(2)

                if not task["done"]:

                    if a.button(
                        "✓ COMPLETE",
                        key=f"complete_{task['id']}"
                    ):

                        complete_task(task["id"])
                        st.rerun()

                else:

                    a.success("Completed")

                if b.button(
                    "DELETE",
                    key=f"delete_{task['id']}"
                ):

                    delete_task(task["id"])
                    st.rerun()

    else:

        st.info("No tasks yet. Create your first task!")


# ==========================================
# SMART NOTES
# ==========================================

elif selected_page == "Notes":

    st.title("▤ Smart Notes")

    st.caption(
        "Capture your thoughts and keep them organized."
    )

    st.divider()

    with st.container(border=True):

        st.subheader("Create a New Note")

        with st.form(
            "new_note_form",
            clear_on_submit=True
        ):

            note_content = st.text_area(
                "Write your note",
                placeholder="Start writing your ideas here...",
                height=150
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

    st.subheader("Saved Notes")

    notes = list_notes()

    if notes:

        for note in notes:

            with st.container(border=True):

                st.markdown(note["content"])
                st.caption(note["created_at"])

    else:

        st.info("No notes saved yet.")


# ==========================================
# EXPENSE TRACKER
# ==========================================

elif selected_page == "Expenses":

    st.title("₹ Expense Tracker")

    st.caption(
        "Understand your spending and manage your money."
    )

    st.divider()

    with st.container(border=True):

        st.subheader("Add New Expense")

        with st.form(
            "new_expense_form",
            clear_on_submit=True
        ):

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

    st.subheader("Expense History")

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


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "✦ SAYUDA AI  |  SPEAK • LEARN • WORK • GROW"
)
