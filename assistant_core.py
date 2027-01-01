
import sqlite3
import re
import os
from pathlib import Path
from datetime import datetime, date, timedelta

import streamlit as st
from dotenv import load_dotenv
from google import genai


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "bol_data.db"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

try:
    if not API_KEY:
        API_KEY = st.secrets.get("GEMINI_API_KEY", None)
except Exception:
    pass

MODEL = "gemini-3.5-flash-lite"


# ==================================================
# GEMINI CLIENT
# ==================================================

@st.cache_resource
def get_gemini_client():

    if not API_KEY:
        return None

    return genai.Client(api_key=API_KEY)


# ==================================================
# DATABASE
# ==================================================

def connect():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    with connect() as c:

        c.execute("""
            CREATE TABLE IF NOT EXISTS tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                due_date TEXT,
                done INTEGER DEFAULT 0,
                created_at TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS notes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT,
                description TEXT,
                created_at TEXT
            )
        """)


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ==================================================
# LANGUAGE DETECTION
# ==================================================

def detect_language(text):

    text = str(text).lower()

    # Devanagari script
    if re.search(r'[\u0900-\u097F]', text):

        marathi_words = [
            "आहे", "माझे", "मला", "कर", "दाखव",
            "सांग", "माझा", "माझी", "उद्या", "आज",
            "लिहून", "ठेव", "खर्च", "काम", "कसे",
            "काय", "तुम्ही", "माझ्या", "पाहिजे"
        ]

        if any(word in text for word in marathi_words):
            return "Marathi"

        return "Hindi"

    # Roman Marathi
    marathi_words = [
        "mala", "majha", "majhi", "majhe",
        "ahe", "aahe", "kar", "sang",
        "dakhav", "thev", "udya", "aaj",
        "kay", "kasa", "kashi", "nahi",
        "pahije", "krupaya", "maza",
        "mhanje", "sathi", "kuthe", "kiti",
        "mala", "karaycha", "karaychi"
    ]

    # Roman Hindi
    hindi_words = [
        "mujhe", "mera", "meri", "mere",
        "hai", "hain", "karo", "batao",
        "dikhao", "rakho", "kal", "kya",
        "kaise", "nahi", "chahiye",
        "kyun", "kab", "kitna", "accha"
    ]

    words = set(re.findall(r'[a-z]+', text))

    marathi_count = sum(
        1 for w in marathi_words if w in words
    )

    hindi_count = sum(
        1 for w in hindi_words if w in words
    )

    if marathi_count > hindi_count:
        return "Marathi"

    if hindi_count > marathi_count:
        return "Hindi"

    return "English"


def localized_message(language, english, marathi, hindi):

    if language == "Marathi":
        return marathi

    if language == "Hindi":
        return hindi

    return english


# ==================================================
# TASKS
# ==================================================

def add_task(title, due_date=None):

    with connect() as c:

        c.execute(
            """
            INSERT INTO tasks(title,due_date,created_at)
            VALUES(?,?,?)
            """,
            (title, due_date, now())
        )


def list_tasks():

    with connect() as c:

        rows = c.execute(
            "SELECT * FROM tasks ORDER BY done, id DESC"
        ).fetchall()

    return [dict(r) for r in rows]


def complete_task(task_id):

    with connect() as c:

        c.execute(
            "UPDATE tasks SET done=1 WHERE id=?",
            (task_id,)
        )


def delete_task(task_id):

    with connect() as c:

        c.execute(
            "DELETE FROM tasks WHERE id=?",
            (task_id,)
        )


# ==================================================
# NOTES
# ==================================================

def add_note(content):

    with connect() as c:

        c.execute(
            """
            INSERT INTO notes(content,created_at)
            VALUES(?,?)
            """,
            (content, now())
        )


def list_notes():

    with connect() as c:

        rows = c.execute(
            "SELECT * FROM notes ORDER BY id DESC"
        ).fetchall()

    return [dict(r) for r in rows]


# ==================================================
# EXPENSES
# ==================================================

def add_expense(amount, category, description):

    with connect() as c:

        c.execute(
            """
            INSERT INTO expenses
            (amount,category,description,created_at)
            VALUES(?,?,?,?)
            """,
            (amount, category, description, now())
        )


def list_expenses():

    with connect() as c:

        rows = c.execute(
            "SELECT * FROM expenses ORDER BY id DESC"
        ).fetchall()

    return [dict(r) for r in rows]


# ==================================================
# SUMMARY
# ==================================================

def get_summary():

    with connect() as c:

        tasks = c.execute(
            "SELECT COUNT(*) FROM tasks WHERE done=0"
        ).fetchone()[0]

        notes = c.execute(
            "SELECT COUNT(*) FROM notes"
        ).fetchone()[0]

        expenses = c.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses"
        ).fetchone()[0]

    return {
        "open_tasks": tasks,
        "notes": notes,
        "expenses": expenses
    }


# ==================================================
# GEMINI AI
# ==================================================

def ask_gemini(question, chat_history=None):

    client = get_gemini_client()

    if client is None:
        return (
            "Gemini API Key not found. "
            "Please check your API settings."
        )

    # Keep only recent messages for faster requests
    history_text = ""

    if chat_history:

        recent_messages = chat_history[-4:]

        history_lines = []

        for item in recent_messages:

            role = (
                "User"
                if item.get("role") == "user"
                else "SAYUDA AI"
            )

            content = str(
                item.get("content", "")
            ).strip()

            if content:

                history_lines.append(
                    f"{role}: {content}"
                )

        history_text = "\n".join(history_lines)

    language = detect_language(question)

    prompt = f"""
You are SAYUDA AI, a smart, friendly and helpful personal AI assistant.

YOUR MAIN GOAL:

Help the user understand things easily.
Give correct, useful and clear answers.
Act like a knowledgeable and patient teacher.

LANGUAGE RULES:

1. Detect the language of the CURRENT question.
2. Reply in exactly the same language.
3. Marathi question = Marathi answer.
4. English question = English answer.
5. Hindi question = Hindi answer.
6. Roman Marathi question = Roman Marathi answer.
7. Roman Hindi question = Roman Hindi answer.
8. If the user mixes languages, use the dominant language.
9. Never let previous conversation language override the current question.
10. Never ask the user to select a language.

IMPORTANT RESPONSE STYLE:

1. Always use very easy and understandable language.
2. Explain difficult words in simple words.
3. Do not give incomplete or one-line answers when
   the user needs an explanation.
4. Give detailed explanations when the question
   requires learning or understanding.
5. Explain step by step when the user asks how
   to do something.
6. Use small and practical examples.
7. Use headings and bullet points when useful.
8. Explain the reason behind important points.
9. If the user asks a simple question, give a short answer.
10. If the user asks for details, explain properly.
11. Do not repeat the same information.
12. Do not add unnecessary introductions.
13. Be friendly, patient and professional.
14. Never make up facts when you are unsure.
15. If you do not know something, say so clearly.

FOR EDUCATIONAL QUESTIONS:

- Explain the meaning first.
- Explain how it works.
- Give a simple example.
- Explain important points.
- Give a short summary when useful.

FOR TECHNICAL QUESTIONS:

- Use beginner-friendly language.
- Give steps in the correct order.
- Explain technical terms simply.
- Give working examples when useful.
- Do not skip important steps.

FOR GENERAL QUESTIONS:

- Answer the actual question directly.
- Include useful details.
- Avoid unnecessary complicated words.

RESPONSE LENGTH:

- Simple question: short and clear answer.
- Normal question: explain with useful details.
- Learning question: detailed explanation with examples.
- Step-by-step question: explain each step clearly.

RECENT CONVERSATION:

{history_text if history_text else "No previous conversation."}

CURRENT QUESTION:

{question}

Detected language: {language}

Now answer the current question.
Use the same language and writing style as the current question.
Make the answer easy to understand and useful.
"""

    try:

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        answer = getattr(response, "text", None)

        if answer and answer.strip():
            return answer.strip()

        return (
            "I could not generate an answer. "
            "Please try again."
        )

    except Exception as exc:

        error = str(exc).lower()

        if "429" in error or "quota" in error:

            return (
                "Gemini API usage limit reached. "
                "Please try again later."
            )

        if "503" in error or "unavailable" in error:

            return (
                "AI server is currently busy. "
                "Please try again shortly."
            )

        if "403" in error or "401" in error:

            return (
                "API Key or permission error. "
                "Please check your API settings."
            )

        if "404" in error:

            return (
                "Gemini model is unavailable. "
                "Please check the model configuration."
            )

        return (
            "AI connection error. "
            "Please check your internet and try again."
        )


# ==================================================
# COMMAND DETECTION
# ==================================================

def parse_and_execute(command, chat_history=None):

    raw = command.strip()
    low = raw.lower()

    if not raw:
        return "Please enter a question or command."

    language = detect_language(raw)

    # --------------------------------------------------
    # SHOW TASKS
    # --------------------------------------------------

    if any(w in low for w in [
        "show my tasks",
        "show tasks",
        "माझे tasks",
        "काम दाखव",
        "tasks दाखव",
        "majhe tasks",
        "task dakhav"
    ]):

        tasks = [
            t for t in list_tasks()
            if not t["done"]
        ]

        if not tasks:

            return localized_message(
                language,
                "No pending tasks found.",
                "सध्या कोणतीही बाकी कामे नाहीत.",
                "अभी कोई पेंडिंग टास्क नहीं है।"
            )

        heading = localized_message(
            language,
            "Your pending tasks:",
            "तुझी बाकी कामे:",
            "आपके बाकी टास्क:"
        )

        return heading + "\n" + "\n".join(
            f"• {t['title']}"
            for t in tasks[:10]
        )

    # --------------------------------------------------
    # SHOW EXPENSES
    # --------------------------------------------------

    if any(w in low for w in [
        "आजचे खर्च",
        "show expenses",
        "my expenses",
        "खर्च दाखव",
        "majhe kharch",
        "kharch dakhav"
    ]):

        expenses = list_expenses()[:10]

        if not expenses:

            return localized_message(
                language,
                "No expenses saved yet.",
                "अजून कोणतेही खर्च सेव्ह केलेले नाहीत.",
                "अभी तक कोई खर्च सेव नहीं किया गया है।"
            )

        heading = localized_message(
            language,
            "Recent expenses:",
            "अलीकडील खर्च:",
            "हाल के खर्च:"
        )

        return heading + "\n" + "\n".join(
            f"• ₹{e['amount']:g} - {e['description']}"
            for e in expenses
        )

    # --------------------------------------------------
    # ADD EXPENSE
    # --------------------------------------------------

    expense_action = any(w in low for w in [
        "expense add",
        "add expense",
        "खर्च add",
        "खर्चाची नोंद",
        "खर्च नोंदव",
        "expense save",
        "kharch add kar"
    ])

    if expense_action:

        match = re.search(
            r'(\d+(?:\.\d{1,2})?)',
            raw
        )

        if not match:

            return localized_message(
                language,
                "Please tell me the expense amount.",
                "कृपया खर्चाची रक्कम सांग.",
                "कृपया खर्च की राशि बताएं।"
            )

        amount = float(match.group(1))

        desc = re.sub(
            r'(?i)(expense|add|save|कर|खर्च|नोंद|₹|rs\.?)',
            ' ',
            raw
        )

        desc = re.sub(
            r'\d+(?:\.\d{1,2})?',
            ' ',
            desc
        )

        desc = desc.strip(" :-,")

        category = "Other"

        for word, cat in [
            ("grocery", "Food"),
            ("groceries", "Food"),
            ("food", "Food"),
            ("जेवण", "Food"),
            ("travel", "Travel"),
            ("प्रवास", "Travel"),
            ("shopping", "Shopping"),
            ("bill", "Bills"),
            ("fee", "Education")
        ]:

            if word in low:
                category = cat
                break

        add_expense(
            amount,
            category,
            desc or category
        )

        return localized_message(
            language,
            f"₹{amount:g} expense successfully saved!",
            f"₹{amount:g} खर्चाची नोंद सेव्ह झाली!",
            f"₹{amount:g} का खर्च सेव हो गया!"
        )

    # --------------------------------------------------
    # SAVE NOTE
    # --------------------------------------------------

    note_action = any(w in low for w in [
        "note save",
        "save note",
        "add note",
        "नोंद लिहून ठेव",
        "लिहून ठेव",
        "note add",
        "note save kar"
    ])

    if note_action:

        content = re.sub(
            r'(?i)(note|save|add|कर|नोंद|लिहून ठेव|this)',
            ' ',
            raw
        ).strip(" :-")

        if content:

            add_note(content)

            return localized_message(
                language,
                "Your note has been saved successfully!",
                "तुझी नोट यशस्वीपणे सेव्ह झाली!",
                "आपका नोट सफलतापूर्वक सेव हो गया!"
            )

        return localized_message(
            language,
            "Please tell me what to save.",
            "काय सेव्ह करायचे ते सांग.",
            "कृपया बताएं क्या सेव करना है।"
        )

    # --------------------------------------------------
    # ADD TASK
    # --------------------------------------------------

    task_action = any(w in low for w in [
        "add task",
        "task add",
        "create task",
        "remind me to",
        "task तयार कर",
        "काम add कर",
        "टास्क add",
        "task add kar"
    ])

    if task_action:

        title = re.sub(
            r'(?i)(add task|task add|create task|add|task|remind me to|कर)',
            ' ',
            raw
        ).strip(" :-")

        if title:

            due = None

            if (
                "उद्या" in raw
                or "tomorrow" in low
                or "udya" in low
            ):

                due = str(
                    date.today() + timedelta(days=1)
                )

            elif (
                "आज" in raw
                or "today" in low
                or "aaj" in low
            ):

                due = str(date.today())

            add_task(title, due)

            return localized_message(
                language,
                f"Task successfully added: {title}",
                f"काम यशस्वीपणे जोडले: {title}",
                f"टास्क सफलतापूर्वक जोड़ा गया: {title}"
            )

        return localized_message(
            language,
            "Please tell me which task to add.",
            "कोणते काम जोडायचे ते सांग.",
            "कृपया बताएं कौन सा टास्क जोड़ना है।"
        )

    # --------------------------------------------------
    # GENERAL AI RESPONSE
    # --------------------------------------------------

    return ask_gemini(
        raw,
        chat_history=chat_history
    )


# ==================================================
# INITIALIZE
# ==================================================

init_db()
