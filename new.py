import tkinter as tk
from tkinter import messagebox
import mysql.connector
import cv2
import pygame
import os
import threading
import time
from deepface import DeepFace
from collections import Counter

# ================= CONFIGURATION & MUSIC =================
pygame.mixer.init()

# Ensure the "music" folder exists with these filenames
MUSIC = {
    "happy": "music/happy.mp3",
    "sad": "music/sad.mp3",
    "angry": "music/angry.mp3",
    "neutral": "music/neutral.mp3",
    "surprise": "music/surprise.mp3",
    "fear": "music/fear.mp3"
}

current_pos = 0

def set_volume(val):
    pygame.mixer.music.set_volume(float(val) / 100)

def adjust_music(seconds):
    global current_pos
    current_pos += seconds
    if current_pos < 0: current_pos = 0
    # Pygame play(loops, start_time)
    pygame.mixer.music.play(-1, current_pos)

# ================= DATABASE CONNECTION =================
def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="YOUR_MYSQL_PASSWORD", 
            database="mood_app"
        )
    except Exception as e:
        messagebox.showerror("DB Error", f"Cannot connect to MySQL: {e}")
        return None

# ================= UI UTILS =================
def clear_screen():
    for widget in root.winfo_children():
        widget.destroy()

def create_modern_btn(parent, text, color, cmd, width=30):
    return tk.Button(parent, text=text, font=("Segoe UI", 11, "bold"), 
                     bg=color, fg="white", width=width, command=cmd, 
                     bd=0, pady=8, cursor="hand2")

# ================= PAGE 1: SIGNUP =================
def show_signup_page():
    clear_screen()
    root.configure(bg="#0f172a")
    
    tk.Label(root, text="📝 Create Account", font=("Segoe UI", 28, "bold"), bg="#0f172a", fg="white").pack(pady=30)

    # All labels set to #94a3b8 for high visibility
    tk.Label(root, text="Full Name", font=("Segoe UI", 11, "bold"), bg="#0f172a", fg="#94a3b8").pack()
    name_ent = tk.Entry(root, width=30, font=("Segoe UI", 12)); name_ent.pack(pady=5)

    tk.Label(root, text="Email ID", font=("Segoe UI", 11, "bold"), bg="#0f172a", fg="#94a3b8").pack()
    email_ent = tk.Entry(root, width=30, font=("Segoe UI", 12)); email_ent.pack(pady=5)

    tk.Label(root, text="Username", font=("Segoe UI", 11, "bold"), bg="#0f172a", fg="#94a3b8").pack()
    user_ent = tk.Entry(root, width=30, font=("Segoe UI", 12)); user_ent.pack(pady=5)

    tk.Label(root, text="Password", font=("Segoe UI", 11, "bold"), bg="#0f172a", fg="#94a3b8").pack()
    pass_ent = tk.Entry(root, width=30, font=("Segoe UI", 12), show="*"); pass_ent.pack(pady=5)

    def register_user():
        n, e, u, p = name_ent.get(), email_ent.get(), user_ent.get(), pass_ent.get()
        if not all([n, e, u, p]):
            messagebox.showerror("Error", "All fields required")
            return
        db = get_db_connection()
        if db:
            cursor = db.cursor()
            try:
                cursor.execute("INSERT INTO users (name, email, username, password) VALUES (%s,%s,%s,%s)", (n,e,u,p))
                db.commit()
                db.close()
                messagebox.showinfo("Success", "Account Created!"); show_login_page()
            except mysql.connector.Error:
                messagebox.showerror("Error", "Username already taken")

    create_modern_btn(root, "Register", "#2563eb", register_user).pack(pady=20)
    tk.Button(root, text="Back to Login", bg="#0f172a", fg="#3b82f6", bd=0, command=show_login_page).pack()

# ================= PAGE 2: LOGIN =================
def show_login_page():
    clear_screen()
    root.configure(bg="#0f172a")

    tk.Label(root, text="🔐 Login", font=("Segoe UI", 32, "bold"), bg="#0f172a", fg="white").pack(pady=(60, 20))

    tk.Label(root, text="Username", font=("Segoe UI", 12, "bold"), bg="#0f172a", fg="#94a3b8").pack(pady=(10, 0))
    u_ent = tk.Entry(root, width=30, font=("Segoe UI", 14), bg="white", fg="black")
    u_ent.pack(pady=5)

    tk.Label(root, text="Password", font=("Segoe UI", 12, "bold"), bg="#0f172a", fg="#94a3b8").pack(pady=(10, 0))
    p_ent = tk.Entry(root, width=30, font=("Segoe UI", 14), bg="white", fg="black", show="*")
    p_ent.pack(pady=5)

    def login_action():
        db = get_db_connection()
        if db:
            cursor = db.cursor()
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (u_ent.get(), p_ent.get()))
            res = cursor.fetchone()
            db.close()
            if res: 
                show_main_app(res[1])
            else: 
                messagebox.showerror("Error", "Invalid username or password")

    create_modern_btn(root, "Login", "#16a34a", login_action).pack(pady=30)
    tk.Button(root, text="Signup", bg="#0f172a", fg="#3b82f6", font=("Segoe UI", 10, "underline"), 
              bd=0, cursor="hand2", command=show_signup_page).pack()

# ================= PAGE 3: MAIN DASHBOARD (UPDATED) =================
def show_main_app(user_fullname):
    clear_screen()
    global current_pos
    current_pos = 0 
    
    tk.Label(root, text=f"🎵 Mood Player: {user_fullname}", font=("Segoe UI", 24, "bold"), 
             bg="#020617", fg="white", pady=15).pack(fill="x")

    main_frame = tk.Frame(root, bg="#0f172a")
    main_frame.pack(expand=True, fill="both")

    global status_label
    status_label = tk.Label(main_frame, text="Scan to Start Music", 
                            font=("Segoe UI", 12, "bold"), bg="#0f172a", fg="#22c55e", justify="center")
    status_label.pack(pady=15)

    # --- DETECTION LOGIC (Keeping your original logic) ---
    def run_detection():
        status_label.config(text="Analyzing Face... Please Wait", fg="#eab308")
        def scan():
            cap = cv2.VideoCapture(0)
            detected_emotions = []
            start_time = time.time()
            while time.time() - start_time < 5: 
                ret, frame = cap.read()
                if not ret: break
                try:
                    result = DeepFace.analyze(frame, actions=["emotion"], enforce_detection=False, detector_backend='opencv')
                    emotion = result[0]["dominant_emotion"]
                    detected_emotions.append(emotion)
                    face = result[0]["region"]
                    cv2.rectangle(frame, (face['x'], face['y']), (face['x']+face['w'], face['y']+face['h']), (0, 255, 0), 2)
                    cv2.putText(frame, "ANALYZING...", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                except: pass
                cv2.imshow("Mood Scanner", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'): break
            cap.release()
            cv2.destroyAllWindows()
            if detected_emotions:
                total_frames = len(detected_emotions)
                counts = Counter(detected_emotions)
                report_lines = [f"{emo.upper()}: {int((count/total_frames)*100)}%" for emo, count in counts.most_common()]
                top_mood = counts.most_common(1)[0][0]
                full_report = " | ".join(report_lines)
                root.after(0, lambda: finalize_results(top_mood, full_report))
            else:
                root.after(0, lambda: status_label.config(text="No face detected. Try again.", fg="#dc2626"))
        threading.Thread(target=scan, daemon=True).start()

    def finalize_results(mood, report):
        status_label.config(text=f"TOP MOOD: {mood.upper()}\n{report}", fg="#22c55e")
        path = MUSIC.get(mood, MUSIC['neutral'])
        if os.path.exists(path):
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)

    # ================= UPDATED BUTTON LAYOUT =================
    
    # 1st Line: Start AI Detection
    create_modern_btn(main_frame, "🎥 Start AI Detection", "#16a34a", run_detection).pack(pady=5)
    
    # 2nd Line: Pause
    create_modern_btn(main_frame, "⏸ Pause", "#eab308", pygame.mixer.music.pause).pack(pady=5)
    
    # 3rd Line: Resume
    create_modern_btn(main_frame, "▶ Resume", "#2563eb", pygame.mixer.music.unpause).pack(pady=5)
    
    # 4th Line: Seek Buttons (-10s and +10s together on one line)
    seek_frame = tk.Frame(main_frame, bg="#0f172a")
    seek_frame.pack(pady=5)
    create_modern_btn(seek_frame, "⏪ -10s", "#475569", lambda: adjust_music(-10), width=14).pack(side="left", padx=5)
    create_modern_btn(seek_frame, "⏩ +10s", "#475569", lambda: adjust_music(10), width=14).pack(side="left", padx=5)

    # 5th Line: Stop Music
    create_modern_btn(main_frame, "⏹ Stop Music", "#dc2626", pygame.mixer.music.stop).pack(pady=5)

    # Volume and Logout
    vol_scale = tk.Scale(main_frame, from_=0, to=100, orient="horizontal", label="Volume Control", 
                         command=set_volume, bg="#0f172a", fg="white", length=350, highlightthickness=0)
    vol_scale.set(70)
    vol_scale.pack(pady=10)

    tk.Button(main_frame, text="Logout", bg="#0f172a", fg="#64748b", bd=0, command=show_login_page).pack(pady=10)
# ================= EXECUTION =================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("AI Mood-Based Music Recommender")
    root.state("zoomed")
    show_login_page()
    root.mainloop()