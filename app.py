"""The chatbot's web page: python app.py, then open http://127.0.0.1:5000"""
from flask import Flask, jsonify, render_template, request

from chatbot.bot import Bot

LONGEST = 500  # letters in one message

app = Flask(__name__, template_folder="chatbot/templates", static_folder="chatbot/static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
bot = Bot()


@app.get("/")
def page():
    return render_template("index.html")


@app.post("/chat")
def chat():
    sent = request.get_json(silent=True)
    message = sent.get("message") if isinstance(sent, dict) else None
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Please type a message."), 400
    if len(message) > LONGEST:
        return jsonify(error=f"Please keep messages under {LONGEST} letters."), 400
    state = sent.get("state")
    answer, state = bot.reply(message.strip(), state if isinstance(state, dict) else None)
    return jsonify(response=answer, state=state)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
