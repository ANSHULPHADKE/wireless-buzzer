import queue
import threading
import tkinter as tk
import winsound
from flask import Flask

app = Flask(__name__)
event_queue = queue.Queue()

ALL_TEAMS = {
    "1": ("TEAM 1 - BLUE",   "#0066FF", "white"),
    "2": ("TEAM 2 - RED",    "#E60000", "white"),
    "3": ("TEAM 3 - GREEN",  "#00B33C", "white"),
    "4": ("TEAM 4 - YELLOW", "#FFD700", "black"),
}

active_teams = {}
locked = False
flash_job = None

HTML_PAGE = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
  <title>Team {team_id} Buzzer</title>
  <style>
    body {{
      margin: 0;
      height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
      background: #121212;
      font-family: Arial, sans-serif;
      touch-action: manipulation;
    }}
    button {{
      width: 85vw;
      height: 65vh;
      font-size: 2.2rem;
      font-weight: bold;
      color: {fg};
      background: {bg};
      border: none;
      border-radius: 24px;
      cursor: pointer;
    }}
    button:active {{
      transform: scale(0.97);
    }}
  </style>
</head>
<body>
  <button onclick="buzz()">BUZZ ({label})</button>
  <script>
    function buzz() {{
      fetch('/buzz/{team_id}', {{ method: 'POST' }});
    }}
  </script>
</body>
</html>
"""

@app.route("/team/<team_id>")
def team_page(team_id):
    if team_id not in active_teams:
        return f"Team {team_id} is not active for this round.", 404
    label, bg, fg = active_teams[team_id]
    return HTML_PAGE.format(team_id=team_id, label=label, bg=bg, fg=fg)

@app.route("/buzz/<team_id>", methods=["POST"])
def buzz(team_id):
    if team_id in active_teams:
        event_queue.put(team_id)
        return "OK", 200
    return "Team not active", 400

def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

threading.Thread(target=run_flask, daemon=True).start()

root = tk.Tk()
root.title("Quiz Buzzer")
root.attributes("-fullscreen", True)
root.configure(bg="#121212")

setup_frame = tk.Frame(root, bg="#121212")
arena_frame = tk.Frame(root, bg="#121212")

# --- Setup Screen (2, 3, or 4 Teams) ---
tk.Label(
    setup_frame,
    text="HOW MANY TEAMS?",
    font=("Arial", 64, "bold"),
    fg="white",
    bg="#121212"
).pack(pady=(0, 30))

btn_row = tk.Frame(setup_frame, bg="#121212")
btn_row.pack()

color_preview = tk.Label(
    setup_frame,
    text="2 Teams: Blue, Red  |  3 Teams: + Green  |  4 Teams: + Yellow",
    font=("Arial", 18),
    fg="#AAAAAA",
    bg="#121212"
)
color_preview.pack(pady=(35, 0))

# --- Arena Screen ---
status_label = tk.Label(
    arena_frame,
    text="READY",
    font=("Arial", 85, "bold"),
    fg="white",
    bg="#121212"
)
status_label.pack(expand=True)

active_list_label = tk.Label(
    arena_frame,
    text="",
    font=("Arial", 22, "bold"),
    fg="#DDDDDD",
    bg="#121212"
)
active_list_label.pack(pady=(0, 10))

hint_label = tk.Label(
    arena_frame,
    text="[R] Reset  |  [T] Change Teams  |  [Esc] Exit",
    font=("Arial", 16),
    fg="#AAAAAA",
    bg="#121212"
)
hint_label.pack(side="bottom", pady=20)

def set_arena_bg(bg_color):
    root.configure(bg=bg_color)
    arena_frame.configure(bg=bg_color)
    status_label.configure(bg=bg_color)
    active_list_label.configure(bg=bg_color)
    hint_label.configure(bg=bg_color)

def flash_screen(team_name, bg_color, fg_color, state=True):
    global flash_job
    current_bg = bg_color if state else "#121212"
    current_fg = fg_color if state else bg_color
    set_arena_bg(current_bg)
    status_label.configure(text=team_name, fg=current_fg)
    active_list_label.configure(fg=current_fg)
    hint_label.configure(fg=current_fg)
    flash_job = root.after(250, flash_screen, team_name, bg_color, fg_color, not state)

def reset_screen(event=None):
    global locked, flash_job
    locked = False
    if flash_job:
        root.after_cancel(flash_job)
        flash_job = None
    set_arena_bg("#121212")
    status_label.configure(text="READY", fg="white")
    active_list_label.configure(fg="#DDDDDD")
    hint_label.configure(fg="#AAAAAA")

def start_round(count):
    global active_teams
    active_teams = {str(i): ALL_TEAMS[str(i)] for i in range(1, count + 1)}
    summary = "   •   ".join(name for name, _, _ in active_teams.values())
    active_list_label.configure(text=f"Active ({count}): {summary}")
    setup_frame.pack_forget()
    arena_frame.pack(fill="both", expand=True)
    reset_screen()

def show_team_picker(event=None):
    global locked, flash_job
    locked = False
    if flash_job:
        root.after_cancel(flash_job)
        flash_job = None
    root.configure(bg="#121212")
    setup_frame.configure(bg="#121212")
    arena_frame.pack_forget()
    setup_frame.pack(expand=True)

for count in (2, 3, 4):
    tk.Button(
        btn_row,
        text=f"{count} TEAMS",
        font=("Arial", 32, "bold"),
        width=10,
        height=2,
        bg="#262626",
        fg="white",
        activebackground="#404040",
        activeforeground="white",
        command=lambda c=count: start_round(c)
    ).pack(side="left", padx=20)

def poll_queue():
    global locked
    while not event_queue.empty():
        team_id = event_queue.get_nowait()
        if not locked and team_id in active_teams:
            locked = True
            name, bg_color, fg_color = active_teams[team_id]
            winsound.Beep(1000, 300)
            flash_screen(name, bg_color, fg_color)
    root.after(20, poll_queue)

root.bind("<r>", reset_screen)
root.bind("<R>", reset_screen)
root.bind("<t>", show_team_picker)
root.bind("<T>", show_team_picker)
root.bind("<Escape>", lambda e: root.destroy())

show_team_picker()
poll_queue()
root.mainloop()
#http://(IP_ADDRESS):5000/team/4