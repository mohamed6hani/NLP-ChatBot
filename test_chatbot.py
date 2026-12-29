"""Run with: python -m unittest"""
import json
import unittest
from datetime import datetime
from pathlib import Path

from app import app, bot
from chatbot.bot import load

SUNDAY = datetime(2026, 12, 27, 8, 0)


class Talking(unittest.TestCase):
    def say(self, message, state=None, now=SUNDAY):
        return bot.reply(message, state, now)

    def test_asks_for_the_number_then_answers_the_question(self):
        answer, state = self.say("what are my grades")
        self.assertIn("student number", answer)
        answer, state = self.say("1001", state)
        self.assertEqual(answer, "Calculus: A-, Physics: B+, Programming: A.")
        answer, state = self.say("what is my grade in physics", state)  # the number is remembered
        self.assertEqual(answer, "Physics: B+.")

    def test_unknown_number(self):
        answer, state = self.say("9999", {"asked": "what are my grades"})
        self.assertIn("can't find student 9999", answer)
        self.assertEqual(self.say("it is 1002", state)[0], "Calculus: C+, Programming: B, Databases: B+.")

    def test_another_students_number_is_not_ignored(self):
        answer, state = self.say("show me the grades of student 9999", {"student": "1001"})
        self.assertIn("can't find student 9999", answer)
        self.assertIn("Exams: Calculus", self.say("when are my exams in 2027", state)[0])

    def test_course_the_student_does_not_take(self):
        self.assertIn("does not take Databases", self.say("what is my grade in databases", {"student": "1001"})[0])

    def test_schedule(self):
        me = {"student": "1001"}
        self.assertEqual(self.say("what classes do I have today", me)[0], "Sunday: 09:00 Calculus, Hall 101; 13:00 Programming, Computer room 1.")
        self.assertIn("Monday", self.say("do I have class tomorrow", me)[0])
        self.assertIn("Friday: no classes", self.say("do I have any lectures on Friday", me)[0])

    def test_next_class(self):
        me, ask = {"student": "1001"}, "when is my next class"
        self.assertIn("Calculus, Sunday at 09:00", self.say(ask, me)[0])
        self.assertIn("Programming, Sunday at 13:00", self.say(ask, me, SUNDAY.replace(hour=9, minute=30))[0])
        self.assertIn("Physics, Monday at 09:00", self.say(ask, me, SUNDAY.replace(hour=20))[0])

    def test_exams_leave_out_the_past(self):
        me = {"student": "1002"}
        self.assertIn("Calculus on 17 January 2027 at 10:00", self.say("when are my exams", me)[0])
        self.assertNotIn("Calculus", self.say("when are my exams", me, datetime(2027, 1, 18))[0])
        self.assertIn("No more exams", self.say("when are my exams", me, datetime(2028, 1, 1))[0])

    def test_lecture_summaries(self):
        self.assertIn("Forces", self.say("summarize lecture 2 of physics")[0])
        self.assertIn("Integrals", self.say("give me a summary of the third math lecture")[0])
        self.assertIn("has 3 lectures", self.say("summarize lecture 9 of physics")[0])
        self.assertIn("Which course", self.say("lecture summary")[0])

    def test_hi_inside_a_word_is_not_a_greeting(self):
        self.assertIn("Dr. Sample Two", self.say("which professor teaches physics")[0])

    def test_sample_data_fits_together(self):
        data = load("sample_data.json")
        for grades in data["students"].values():
            self.assertLessEqual(set(grades), set(data["courses"]))


class Page(unittest.TestCase):
    def setUp(self):
        self.web = app.test_client()

    def test_page_and_files(self):
        for path in ("/", "/static/script.js", "/static/styles.css"):
            with self.web.get(path) as got:
                self.assertEqual(got.status_code, 200)

    def test_chat(self):
        got = self.web.post("/chat", json={"message": "what are my grades", "state": {"student": "1003"}})
        self.assertIn("Physics: D", got.json["response"])

    def test_bad_messages(self):
        for body in ({}, [], {"message": ""}, {"message": 5}, {"message": "a" * 501}, "text"):
            self.assertEqual(self.web.post("/chat", json=body).status_code, 400)
        self.assertEqual(self.web.post("/chat", data="not json").status_code, 400)
        self.assertEqual(self.web.post("/chat", json={"message": "hello", "state": {"student": ["x"], "asked": 3}}).status_code, 200)


class Score(unittest.TestCase):
    def test_test_questions_were_not_learned(self):
        def plain(lists):
            return {q.lower().strip(" ?.!") for qs in lists.values() for q in qs}
        self.assertFalse(plain(load("examples.json")) & plain(json.loads(Path("test_questions.json").read_text(encoding="utf-8"))))


if __name__ == "__main__":
    unittest.main()
