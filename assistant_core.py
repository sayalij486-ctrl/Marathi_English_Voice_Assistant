
import sqlite3
import re
import os
import time
from pathlib import Path
from datetime import datetime, date, timedelta

import streamlit as st
from dotenv import load_dotenv
from google import genai


# ---------------- CONFIGURATION ----------------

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


# ---------------- DATABASE ----------------

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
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


# ---------------- TASKS ----------------

def add_task(title, due_date=None):
    with connect() as c:
        c.execute(
            "INSERT INTO tasks(title,due_date,created_at) VALUES(?,?,?)",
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


# ---------------- NOTES ----------------

def add_note(content):
    with connect() as c:
        c.execute(
            "INSERT INTO notes(content,created_at) VALUES(?,?)",
            (content, now())
        )


def list_notes():
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM notes ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------- EXPENSES ----------------

def add_expense(amount, category, description):
    with connect() as c:
        c.execute("""
            INSERT INTO expenses
            (amount,category,description,created_at)
            VALUES(?,?,?,?)
        """, (amount, category, description, now()))


def list_expenses():
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM expenses ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------- SUMMARY ----------------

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


# ---------------- GEMINI AI WITH MEMORY ----------------

def ask_gemini(question, chat_history=None):

    if not API_KEY:
        return (
            "Gemini API Key सापडली नाही. "
            "Streamlit Cloud Secrets किंवा local .env तपास."
        )

    history_text = ""

    if chat_history:
        recent_messages = chat_history[-12:]
        history_lines = []

        for item in recent_messages:
            role = (
                "User"
                if item.get("role") == "user"
                else "SAYUDA AI"
            )

            content = str(item.get("content", "")).strip()

            if content:
                history_lines.append(f"{role}: {content}")

        history_text = "\n".join(history_lines)

    prompt = f"""
You are SAYUDA AI, an intelligent and friendly personal AI assistant.

Your instructions:
1. Answer questions on any general topic.
2. Understand Marathi, Hindi, English and Roman Marathi.
3. Reply in the same language used by the user.
4. Explain difficult topics in simple words.
5. Help with studies, coding, career, technology,
   writing and everyday questions.
6. Give useful examples when needed.
7. Be friendly, natural and conversational.
8. Never pretend to know something you do not know.
9. Use the recent conversation to understand follow-up questions.
10. Do not claim to remember details that are not in the conversation.

Recent conversation:
{history_text if history_text else "No previous conversation."}

Current user question:
{question}
"""

    try:
        client = genai.Client(api_key=API_KEY)

        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=prompt
                )

                answer = getattr(response, "text", None)

                if answer:
                    return answer.strip()

                return "मला उत्तर मिळालं नाही. पुन्हा विचारशील का?"

            except Exception as exc:
                error = str(exc)
                error_lower = error.lower()

                temporary_error = (
                    "503" in error
                    or "unavailable" in error_lower
                    or "high demand" in error_lower
                    or "429" in error
                )

                if temporary_error and attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue

                if "429" in error:
                    return (
                        "Gemini ची Free API usage limit सध्या "
                        "संपली असू शकते. थोड्या वेळाने पुन्हा प्रयत्न कर."
                    )

                if "503" in error or "high demand" in error_lower:
                    return (
                        "Gemini server वर सध्या जास्त load आहे. "
                        "थोड्या वेळाने पुन्हा प्रश्न विचार."
                    )

                if "403" in error or "401" in error:
                    return (
                        "API Key किंवा API permission मध्ये समस्या आहे. "
                        "Google AI Studio आणि Streamlit Secrets तपास."
                    )

                if "404" in error:
                    return (
                        "सध्या निवडलेला Gemini model उपलब्ध नाही. "
                        "Model configuration तपासावी लागेल."
                    )

                return (
                    "AI connection मध्ये समस्या आली. "
                    "API settings आणि Internet connection तपास."
                )

    except Exception:
        return "SAYUDA AI ला connect करता आलं नाही. पुन्हा प्रयत्न कर."


# ---------------- COMMAND DETECTION ----------------

def parse_and_execute(command, chat_history=None):

    raw = command.strip()
    low = raw.lower()

    if not raw:
        return "काहीतरी विचार ना! मी ऐकतेय. 😊"

    # Show pending tasks
    if any(w in low for w in [
        "show my tasks", "show tasks",
        "माझे tasks", "काम दाखव", "tasks दाखव"
    ]):
        tasks = [t for t in list_tasks() if not t["done"]]

        if not tasks:
            return "सध्या कोणतेही pending tasks नाहीत."

        return "तुझे pending tasks:\n" + "\n".join(
            f"• {t['title']}" for t in tasks[:10]
        )

    # Show expenses
    if any(w in low for w in [
        "आजचे खर्च", "show expenses",
        "my expenses", "खर्च दाखव"
    ]):
        expenses = list_expenses()[:10]

        if not expenses:
            return "अजून expenses save केलेले नाहीत."

        return "Recent expenses:\n" + "\n".join(
            f"• ₹{e['amount']:g} - {e['description']}"
            for e in expenses
        )

    # Add expense
    expense_action = any(w in low for w in [
        "expense add", "add expense",
        "खर्च add", "खर्चाची नोंद",
        "खर्च नोंदव", "expense save"
    ])

    if expense_action:
        match = re.search(r'(\d+(?:\.\d{1,2})?)', raw)

        if not match:
            return "किती रुपये खर्च झाले ते सांग."

        amount = float(match.group(1))

        desc = re.sub(
            r'(?i)(expense|add|save|कर|खर्च|नोंद|₹|rs\.?)',
            ' ',
            raw
        )

        desc = re.sub(r'\d+(?:\.\d{1,2})?', ' ', desc)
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

        add_expense(amount, category, desc or category)
        return f"₹{amount:g} expense successfully saved! ✨"

    # Save note
    note_action = any(w in low for w in [
        "note save", "save note",
        "add note", "नोंद लिहून ठेव",
        "लिहून ठेव", "note add"
    ])

    if note_action:
        content = re.sub(
            r'(?i)(note|save|add|कर|नोंद|लिहून ठेव|this)',
            ' ',
            raw
        ).strip(" :-")

        if content:
            add_note(content)
            return "तुझी note successfully save केली! ✨"

        return "काय save करायचं ते सांग."

    # Add task
    task_action = any(w in low for w in [
        "add task", "task add",
        "create task", "remind me to",
        "task तयार कर", "काम add कर",
        "टास्क add"
    ])

    if task_action:
        title = re.sub(
            r'(?i)(add task|task add|create task|add|task|remind me to|कर)',
            ' ',
            raw
        ).strip(" :-")

        if title:
            due = None

            if "उद्या" in raw or "tomorrow" in low:
                due = str(date.today() + timedelta(days=1))

            elif "आज" in raw or "today" in low:
                due = str(date.today())

            add_task(title, due)
            return f"Task successfully added: {title} ✨"

        return "कुठलं task add करायचं ते सांग."

    # General AI answer with conversation memory
    return ask_gemini(raw, chat_history=chat_history)


# ---------------- INITIALIZE DATABASE ----------------

init_db()
