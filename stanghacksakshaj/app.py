from flask import Flask, request, jsonify, send_file
import os, json
from datetime import datetime

app = Flask(__name__)
DATA_FILE = "users.json"

if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump({}, f)

def load_users():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(DATA_FILE, "w") as f:
        json.dump(users, f, indent=2)

def parse_dt(dt_str):
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unrecognised datetime format: {dt_str}")

def get_status(due, completed_at):
    due_dt = parse_dt(due)
    comp_dt = parse_dt(completed_at)
    if comp_dt < due_dt:
        return "Early"
    elif comp_dt == due_dt:
        return "On Time"
    else:
        return "Late"

@app.route("/")
def index():
    return send_file("index.html")

@app.route("/api/user/add", methods=["POST"])
def add_user():
    data = request.json
    username = data.get("username", "").strip()
    if not username:
        return jsonify({"success": False, "msg": "Enter username"})
    users = load_users()
    if username not in users:
        users[username] = {"tasks": []}
        save_users(users)
        return jsonify({"success": True, "msg": f"User {username} created"})
    return jsonify({"success": True, "msg": f"Logged in as {username}"})

@app.route("/api/task/add", methods=["POST"])
def add_task():
    data = request.json
    username = data.get("username")
    title = data.get("title")
    due = data.get("due")
    if not title or not due:
        return jsonify({"success": False, "msg": "Task and due date required"})
    users = load_users()
    if username not in users:
        return jsonify({"success": False, "msg": "User not found"})
    users[username]["tasks"].append({
        "title": title,
        "due": due,
        "completed": False,
        "completed_at": None
    })
    save_users(users)
    return jsonify({"success": True, "msg": "Task added"})

@app.route("/api/task/complete", methods=["POST"])
def complete_task():
    data = request.json
    username = data.get("username")
    title = data.get("title")
    users = load_users()
    if username not in users:
        return jsonify({"success": False, "msg": "User not found"})
    for task in users[username]["tasks"]:
        if task["title"] == title and not task["completed"]:
            comp_time = datetime.now().strftime("%Y-%m-%dT%H:%M")
            task["completed"] = True
            task["completed_at"] = comp_time
            status = get_status(task["due"], comp_time)
            save_users(users)
            return jsonify({"success": True, "status": status})
    return jsonify({"success": False, "msg": "Task not found or already completed"})

@app.route("/api/user/tasks", methods=["GET"])
def user_tasks():
    username = request.args.get("username")
    users = load_users()
    if username not in users:
        return jsonify({"success": False, "msg": "User not found"})
    tasks = users[username]["tasks"]
    for t in tasks:
        if t["completed"] and t["completed_at"]:
            t["status"] = get_status(t["due"], t["completed_at"])
    return jsonify({"success": True, "tasks": tasks})

@app.route("/api/leaderboard", methods=["GET"])
def leaderboard():
    users = load_users()
    board = []
    for user, data in users.items():
        completed = sum(1 for t in data["tasks"] if t["completed"])
        board.append({"username": user, "completed": completed})
    board.sort(key=lambda x: x["completed"], reverse=True)
    return jsonify({"leaderboard": board})

if __name__ == "__main__":
    app.run(debug=True)