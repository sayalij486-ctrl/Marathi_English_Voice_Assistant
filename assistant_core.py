
import sqlite3
import re
import os
from pathlib import Path
from datetime import datetime, date, timedelta

from dotenv import load_dotenv
from google import genai


# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "bol_data.db"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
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
        c.execute(
            """INSERT INTO expenses
            (amount,category,description,created_at)
            VALUES(?,?,?,?)""",
            (amount, category, description, now())
        )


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


# ---------------- GEMINI AI ----------------

def ask_gemini(question):

    if not API_KEY:
        return (
            "Gemini API Key सापडली नाही. "
            "Project folder मधील .env फाइल तपास."
        )

    try:
        client = genai.Client(api_key=API_KEY)

        prompt = f"""
You are SAYUDA AI, a friendly and intelligent personal AI assistant.

Instructions:
- Answer general questions on any topic.
- Understand Marathi, English and Roman Marathi.
- Reply in the same language used by the user.
- Explain things in simple, clear language.
- Help with studies, coding, career, technology,
  writing, ideas and everyday questions.
- Be friendly, useful and conversational.
- Do not say that you only understand fixed commands.
- If you do not know something, be honest.

User question:
{question}
"""

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        if response.text:
            return response.text.strip()

        return "मला उत्तर मिळालं नाही. पुन्हा एकदा विचारशील का?"

    except Exception as exc:
        error = str(exc)

        if "429" in error:
            return "AI ची Free usage limit सध्या संपली असू शकते. थोड्या वेळाने पुन्हा प्रयत्न कर."

        if "403" in error or "401" in error:
            return "API Key किंवा API access मध्ये समस्या आहे. .env आणि AI Studio तपास."

        if "404" in error:
            return "AI Model उपलब्ध नाही. Model configuration तपासावी लागेल."

        return f"AI connection मध्ये समस्या आली: {error[:400]}"


# ---------------- COMMAND DETECTION ----------------

def parse_and_execute(command):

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

    # General AI answer for everything else
    return ask_gemini(raw)
