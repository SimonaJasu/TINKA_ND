"""Paprasta web sąsaja tam pačiam chatbotui (Flask).

Paleidimas:
    python app.py
ir naršyklėje atidaryti http://127.0.0.1:5000
"""

from flask import Flask, jsonify, render_template, request

from chatbot import BoardGamesChatbot

app = Flask(__name__)
bot = BoardGamesChatbot()  # modelis išmokomas vieną kartą, paleidžiant serverį


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("klausimas", ""))[:500]
    return jsonify(bot.reply(question))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
