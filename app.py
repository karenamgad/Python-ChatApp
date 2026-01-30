from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
from openai import OpenAI
import random
import os

app = Flask(__name__)
socketio = SocketIO(app)

# OpenAI client setup
try:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    if client is None:
        print("OpenAI client not initialized. Check your API key.")
except Exception as e:
    print("OpenAI initialization error:", e)
    client = None

# Connected users
users = {}

# AI user info
AI_USER = {
    "username": "AI Assistant",
    "avatar": "https://cdn-icons-png.flaticon.com/512/4712/4712109.png"
}

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on("connect")
def handle_connect():
    username = f"User_{random.randint(1000,9999)}"
    gender = random.choice(["girl","boy"])
    avatar_url = f"https://avatar.iran.liara.run/public/{gender}?username={username}"

    users[request.sid] = {"username": username, "avatar": avatar_url}

    emit("user_joined", {"username": username, "avatar": avatar_url}, broadcast=True)
    emit("set_username", {"username": username})

@socketio.on("disconnect")
def handle_disconnect():
    user = users.pop(request.sid, None)
    if user:
        emit("user_left", {"username": user["username"]}, broadcast=True)

def get_ai_response(prompt):
    if not client:
        return "AI is unavailable: missing or invalid API key."
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant in a chat app."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        print("OpenAI error:", e)
        return f"AI error: {e}"

@socketio.on("send_message")
def handle_message(data):
    user = users.get(request.sid)
    message = data.get("message", "").strip()
    if not user or not message:
        return

    print(f"User message: {message}")

    # Emit user message
    emit("new_message", {
        "username": user["username"],
        "avatar": user["avatar"],
        "message": message
    }, broadcast=True)

    # Handle AI messages
    if message.startswith("/ai"):
        prompt = message.replace("/ai", "").strip()
        if not prompt:
            emit("new_message", {
                "username": AI_USER["username"],
                "avatar": AI_USER["avatar"],
                "message": "Please type a prompt after /ai"
            }, broadcast=True)
            return

        print(f"Prompt to AI: {prompt}")
        ai_reply = get_ai_response(prompt)
        print(f"AI reply: {ai_reply}")

        emit("new_message", {
            "username": AI_USER["username"],
            "avatar": AI_USER["avatar"],
            "message": ai_reply
        }, broadcast=True)

@socketio.on("update_username")
def handle_update_username(data):
    old_username = users[request.sid]["username"]
    new_username = data.get("username", "").strip()
    if new_username:
        users[request.sid]["username"] = new_username
        emit("username_updated", {
            "old_username": old_username,
            "new_username": new_username
        }, broadcast=True)

if __name__ == "__main__":
    socketio.run(app)
