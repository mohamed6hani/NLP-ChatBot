# NLP ChatBot

A chatbot for students, with a web page to talk to it. It works out what a message is about, then answers questions about grades, classes, exams, lecture summaries and teachers, and points to the right office for everything else.

![A chat about grades, the next class and a missed lecture](images/chat.png)

The first version is from 2024 and looked for fixed words, such as "grades". In December 2026 it was rebuilt to understand questions asked in other words.

> **All answers come from invented sample data.** There are no real students, teachers or courses in it.

## Results

Both versions got the same 94 questions, written before this version was built and never used to teach it.

| | 2024 version | This version |
|---|---|---|
| Understood what the student wants (74 questions) | 7% | **86%** |
| Turned down questions that are not about university (20 questions) | 17 | **18** |

The old version missed "did I pass physics?" because it does not contain the word "grades", and greeted anyone who wrote "which" because it contains "hi".

The questions were written by one person, so real students would ask things it has not met. Run `python evaluate.py` to see the score and every mistake.

## Run it

Tested with Python 3.10.

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and ask something. For grades, classes and exams, use student number 1001, 1002 or 1003.

## How it works

1. **Finding the topic.** The message is turned into numbers from its words and pieces of words, so small typing mistakes matter less. A logistic regression model, taught with about 300 example sentences, picks one of 18 topics. If it is not sure enough, the bot says so instead of guessing.
2. **Finding the details.** Simple rules pick out the course, the day, the lecture number and the student number. If the student number is missing, the bot asks for it and then answers the first question.
3. **Answering.** The answer is looked up in `chatbot/sample_data.json`.

Everything runs on your own computer, with no outside AI service. Chats are kept only in your browser.

| File | What it does |
|---|---|
| `chatbot/bot.py` | Finds the topic and builds the answer |
| `chatbot/examples.json` | The sentences it learned from |
| `chatbot/sample_data.json` | The invented courses, students and answers |
| `app.py` | The web page |
| `evaluate.py`, `test_questions.json` | The score above |
| `test_chatbot.py` | Tests: `python -m unittest` |

## Limits

- English only.
- Anyone who types a student number sees that student's grades. That is fine for invented data; with real data it would need a login.
- It answers one question at a time and does not make up new text.
