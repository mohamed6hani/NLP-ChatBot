"""Scores this chatbot and its 2024 web version on questions neither has seen: python evaluate.py"""
import json
from pathlib import Path

from chatbot.bot import Bot, load

REFUSED = {"off_topic", "unsure"}


def web_2024(message):
    """The topics that the 2024 version's answer fits, by its original rules."""
    message = message.lower()
    if any(g in message for g in ("hello", "hi", "hey", "greetings")):
        return {"greeting"}
    for word, topic in (("grades", "grades"), ("schedule", "schedule"), ("summary", "summary")):
        if word in message:
            return {topic}
    return {"help", *REFUSED}


def main():
    questions = json.loads(Path("test_questions.json").read_text(encoding="utf-8"))
    topics = Bot().topics
    bots = {"Web version, 2024": web_2024, "This version": lambda m: REFUSED if topics.find(m) in REFUSED else {topics.find(m)}}
    asked = [(q, t) for t, qs in questions.items() for q in qs if t != "off_topic"]
    for name, bot in bots.items():
        right = [t in bot(q) for q, t in asked]
        refused = [bool(REFUSED & bot(q)) for q in questions["off_topic"]]
        print(f"{name}: understood {sum(right)} of {len(right)} ({sum(right) / len(right):.0%}), "
              f"turned down {sum(refused)} of {len(refused)} questions that are not about university")
    print("\nMistakes of this version:")
    for topic, qs in questions.items():
        for q in qs:
            found = topics.find(q)
            if found != topic and not (topic in REFUSED and found in REFUSED):
                print(f"  {q!r}: took it as {found}, is {topic}")


if __name__ == "__main__":
    main()
