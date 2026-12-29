"""Works out what a student is asking about, then answers from the sample data."""
import json
import re
from datetime import datetime
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

HERE = Path(__file__).resolve().parent
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ORDER = {"first": 1, "1st": 1, "one": 1, "second": 2, "2nd": 2, "two": 2, "third": 3, "3rd": 3, "three": 3}
SURE = 0.25  # below this the bot says it did not understand; chosen by cross-validation on examples.json
NEEDS_STUDENT = {"grades", "schedule", "exams"}
HELP = ("I can tell you your grades, classes and exams, sum up a lecture, or say who teaches a course. "
        "I also know about the library, registration, fees, documents, IT support, careers, health and campus life.")
SMALL_TALK = {
    "greeting": "Hello! " + HELP,
    "help": HELP,
    "thanks": "You're welcome!",
    "goodbye": "Goodbye, and good luck with your studies!",
    "off_topic": "I only know about university life. " + HELP,
    "unsure": "I'm not sure what you mean. " + HELP,
}


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


class Topics:
    """Finds the topic of a message, having learned from the sentences in examples.json."""

    def __init__(self, examples):
        words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        letters = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)  # copes with typing mistakes
        self.model = make_pipeline(make_union(words, letters), LogisticRegression(C=10, class_weight="balanced", max_iter=2000))
        self.model.fit([e for es in examples.values() for e in es], [t for t, es in examples.items() for _ in es])

    def find(self, message):
        chances = self.model.predict_proba([message])[0]
        best = chances.argmax()
        return str(self.model.classes_[best]) if chances[best] >= SURE else "unsure"


class Bot:
    def __init__(self, examples=None, data=None):
        self.topics = Topics(examples or load("examples.json"))
        self.data = data or load("sample_data.json")

    def reply(self, message, state=None, now=None):
        """The answer, and what to remember for the next message (student number, and the question still open)."""
        state = {k: v for k, v in (state or {}).items() if k in ("student", "asked") and isinstance(v, str)}
        now = now or datetime.now()
        number = re.search(r"\b\d{4}\b", message)
        waiting = state.pop("asked", None)
        if number and (waiting or message.strip() == number.group()):
            if number.group() not in self.data["students"]:
                return f"I can't find student {number.group()}. Try 1001, 1002 or 1003.", {**state, **({"asked": waiting} if waiting else {})}
            state["student"] = number.group()
            if not waiting:
                return f"Thanks, I'll use student {number.group()}. What would you like to know?", state
            message = waiting
        elif number and number.group() in self.data["students"]:
            state["student"] = number.group()

        topic = self.topics.find(message)
        if topic in SMALL_TALK:
            return SMALL_TALK[topic], state
        if topic in self.data["answers"]:
            return self.data["answers"][topic], state
        course = self.course(message)
        if topic in NEEDS_STUDENT:
            if number and number.group() not in self.data["students"] and not number.group().startswith("20"):  # 20.. is a year
                return f"I can't find student {number.group()}. Try 1001, 1002 or 1003.", state
            if state.get("student") not in self.data["students"]:
                return "What is your student number? (Try 1001, 1002 or 1003.)", {"asked": message}
            courses = self.data["students"][state["student"]]
            if course and course not in courses:
                return f"Student {state['student']} does not take {self.data['courses'][course]['title']}.", state
            return getattr(self, topic)(message, courses, course, now), state
        return getattr(self, topic)(message, course), state

    def course(self, message):
        words = re.findall(r"[a-z]+", message.lower())
        return next((key for key, c in self.data["courses"].items() if any(w in words for w in (key, *c["also"]))), None)

    def title(self, course):
        return self.data["courses"][course]["title"]

    def grades(self, message, courses, course, now):
        return ", ".join(f"{self.title(c)}: {g}" for c, g in courses.items() if course in (None, c)) + "."

    def schedule(self, message, courses, course, now):
        text = message.lower()
        day = next((d for d in DAYS if d.lower() in text), None)
        day = DAYS[now.weekday()] if "today" in text else DAYS[(now.weekday() + 1) % 7] if "tomorrow" in text else day
        classes = [(d, t, room, c) for c in courses if course in (None, c) for d, t, room in self.data["courses"][c]["times"]]
        if day:
            found = sorted(x for x in classes if x[0] == day)
            return f"{day}: " + ("; ".join(f"{t} {self.title(c)}, {room}" for _, t, room, c in found) if found else "no classes") + "."

        def wait(lesson):
            """Minutes from now until the lesson starts."""
            hour, minute = map(int, lesson[1].split(":"))
            week = 7 * 24 * 60
            return ((DAYS.index(lesson[0]) - now.weekday()) * 24 * 60 + (hour - now.hour) * 60 + minute - now.minute) % week

        classes.sort(key=wait)
        if "next" in text or "room" in text or "where" in text:
            d, t, room, c = classes[0]
            return f"Your next class is {self.title(c)}, {d} at {t} in {room}."
        return "Your next classes: " + "; ".join(f"{d} {t} {self.title(c)}, {room}" for d, t, room, c in classes) + "."

    def exams(self, message, courses, course, now):
        dates = sorted((self.data["courses"][c]["exam"], c) for c in courses if course in (None, c))
        coming = [(d, c) for d, c in dates if datetime.fromisoformat(d) >= now]
        if not coming:
            return "No more exams are planned."
        return "Exams: " + "; ".join(f"{self.title(c)} on {datetime.fromisoformat(d):%d %B %Y at %H:%M}" for d, c in coming) + "."

    def summary(self, message, course):
        found = re.search(r"\b([1-9]\d?)\b", message)
        number = int(found.group(1)) if found else next((n for w, n in ORDER.items() if re.search(rf"\b{w}\b", message.lower())), None)
        if not course or not number:
            return "Which course and which lecture? For example: summarise lecture 2 of physics."
        lectures = self.data["courses"][course]["lectures"]
        if number > len(lectures):
            return f"{self.title(course)} has {len(lectures)} lectures so far."
        return f"{self.title(course)}, lecture {number}. {lectures[number - 1]}"

    def professor(self, message, course):
        if not course:
            return "Which course? I know " + ", ".join(c["title"] for c in self.data["courses"].values()) + "."
        c = self.data["courses"][course]
        return f"{c['title']} is taught by {c['teacher']} ({c['email']}). Office hours: {c['office_hours']}."
