"""
SprintLens Pro — Agile Sprint Analytics Dashboard
Fully user-driven: no hardcoded data. All data entered at runtime.
Requires Python 3.8+  |  Only stdlib (tkinter) needed.
Run:  python sprintlens_pro.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import math
import json
import os
from datetime import datetime

# ─── Color Palette ─────────────────────────────────────────────────────────
BG        = "#080B14"
BG2       = "#0D1120"
BG3       = "#111828"
CARD      = "#131A2E"
CARD2     = "#1A2240"
BORDER    = "#1E2A45"
BORDER2   = "#243050"
A1        = "#4F8EFF"
A2        = "#00E5C8"
A3        = "#FF5F7E"
A4        = "#FFB800"
A1D       = "#0D1F3C"
A2D       = "#002D28"
A3D       = "#2D0A12"
A4D       = "#2D2000"
SUCCESS   = "#00C896"
WARNING   = "#FF9800"
DANGER    = "#FF4560"
TXT       = "#E2E8F8"
MUTED     = "#4A5578"
MUTED2    = "#6B7A9F"

MEMBER_COLORS = [A1, A2, A3, A4, SUCCESS, "#A855F7", "#FB923C", "#34D399"]

PRIORITY_COLORS = {"HIGH": DANGER, "MEDIUM": WARNING, "LOW": A2}
STATUS_COLORS   = {"Done": SUCCESS, "In Progress": A1, "To Do": MUTED2, "Blocked": DANGER}

DATA_FILE = "sprintlens_data.json"


# ─── Data Store ────────────────────────────────────────────────────────────
class DataStore:
    def __init__(self):
        self.members      = []   # {name, role, velocity, tasks, quality, collaboration, commits, color}
        self.sprints      = []   # {name, total_points, planned, completed, bugs, days, daily_logs:[]}
        self.backlog      = []   # {id, title, priority, status, points, assignee}
        self.psp_logs     = []   # {member, date, phase, task, planned, actual}
        self.active_sprint= ""
        self.load()

    def save(self):
        try:
            data = {
                "members":       self.members,
                "sprints":       self.sprints,
                "backlog":       self.backlog,
                "psp_logs":      self.psp_logs,
                "active_sprint": self.active_sprint,
            }
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def load(self):
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
            self.members       = data.get("members", [])
            self.sprints       = data.get("sprints", [])
            self.backlog       = data.get("backlog", [])
            self.psp_logs      = data.get("psp_logs", [])
            self.active_sprint = data.get("active_sprint", "")
        except Exception:
            pass


# ─── Helpers ───────────────────────────────────────────────────────────────
def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def safe_int(v, default=0):
    try:
        return int(v)
    except (ValueError, TypeError):
        return default

def safe_float(v, default=0.0):
    try:
        return float(v)
    except (ValueError, TypeError):
        return default

def avg(lst):
    return sum(lst) / len(lst) if lst else 0


# ─── Styled Widgets ────────────────────────────────────────────────────────
def make_label(parent, text, size=11, bold=False, color=TXT, font_name="Consolas", **kw):
    weight = "bold" if bold else "normal"
    return tk.Label(parent, text=text, font=(font_name, size, weight),
                    bg=kw.pop("bg", CARD), fg=color, **kw)

def make_entry(parent, textvariable=None, width=24, **kw):
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 bg=BG3, fg=TXT, insertbackground=TXT,
                 relief="flat", bd=0, font=("Consolas", 11),
                 highlightthickness=1, highlightbackground=BORDER2,
                 highlightcolor=A1, **kw)
    return e

def make_combobox(parent, values, textvariable=None, width=22):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Dark.TCombobox",
                    fieldbackground=BG3, background=CARD2,
                    foreground=TXT, selectbackground=A1D,
                    selectforeground=TXT, bordercolor=BORDER2,
                    arrowcolor=A1, lightcolor=BG3, darkcolor=BG3)
    cb = ttk.Combobox(parent, values=values, textvariable=textvariable,
                      width=width, style="Dark.TCombobox",
                      font=("Consolas", 11), state="readonly")
    return cb

def make_button(parent, text, command, color=A1, bg_color=None, small=False, **kw):
    bg = bg_color or A1D
    pad = (6, 4) if small else (12, 7)
    btn = tk.Button(parent, text=text, command=command,
                    bg=bg, fg=color, activebackground=color,
                    activeforeground=BG, relief="flat", bd=0,
                    font=("Consolas", 9 if small else 11, "bold"),
                    padx=pad[0], pady=pad[1],
                    cursor="hand2",
                    highlightthickness=1, highlightbackground=color,
                    **kw)
    return btn

def make_frame(parent, bg=CARD, **kw):
    return tk.Frame(parent, bg=bg, **kw)

def separator(parent, bg=BORDER):
    return tk.Frame(parent, bg=bg, height=1)


# ─── Modal Base ────────────────────────────────────────────────────────────
class ModalDialog(tk.Toplevel):
    def __init__(self, parent, title, width=480, height=500):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=CARD2)
        self.resizable(False, False)
        # Center on parent
        parent.update_idletasks()
        px = parent.winfo_rootx() + parent.winfo_width() // 2 - width // 2
        py = parent.winfo_rooty() + parent.winfo_height() // 2 - height // 2
        self.geometry(f"{width}x{height}+{px}+{py}")
        self.transient(parent)
        self.grab_set()

        # Title bar
        hdr = make_frame(self, bg=CARD2)
        hdr.pack(fill="x", padx=0, pady=0)
        tk.Label(hdr, text=title, font=("Consolas", 13, "bold"),
                 bg=CARD2, fg=TXT).pack(side="left", padx=20, pady=14)
        tk.Button(hdr, text="✕", command=self.destroy,
                  bg=CARD2, fg=MUTED, relief="flat", bd=0,
                  font=("Consolas", 13), cursor="hand2",
                  activebackground=DANGER, activeforeground=TXT).pack(side="right", padx=16)
        separator(self, bg=BORDER).pack(fill="x")

        self.body_frame = make_frame(self, bg=CARD2)
        self.body_frame.pack(fill="both", expand=True, padx=20, pady=16)

    def field(self, label, row, col=0, span=1):
        f = make_frame(self.body_frame, bg=CARD2)
        f.grid(row=row, column=col, columnspan=span,
               sticky="ew", padx=4, pady=5)
        tk.Label(f, text=label.upper(), font=("Consolas", 8),
                 bg=CARD2, fg=MUTED2).pack(anchor="w")
        return f

    def add_buttons(self, ok_text="Save", ok_cmd=None):
        separator(self, bg=BORDER).pack(fill="x")
        bf = make_frame(self, bg=CARD2)
        bf.pack(fill="x", padx=20, pady=12)
        make_button(bf, "Cancel", self.destroy,
                    color=MUTED2, bg_color=BG3).pack(side="right", padx=(6, 0))
        make_button(bf, ok_text, ok_cmd or self.destroy,
                    color=BG, bg_color=A1).pack(side="right")


# ─── Add / Edit Member Modal ───────────────────────────────────────────────
class MemberModal(ModalDialog):
    def __init__(self, parent, app, member=None, index=None):
        super().__init__(parent, "Edit Member" if member else "Add Team Member", 460, 520)
        self.app   = app
        self.index = index
        self.result = None

        bf = self.body_frame
        bf.columnconfigure(0, weight=1)
        bf.columnconfigure(1, weight=1)

        # Fields
        self.v_name  = tk.StringVar(value=member.get("name", "")  if member else "")
        self.v_role  = tk.StringVar(value=member.get("role", "")  if member else "")
        self.v_vel   = tk.StringVar(value=str(member.get("velocity", ""))    if member else "")
        self.v_tasks = tk.StringVar(value=str(member.get("tasks", ""))       if member else "")
        self.v_qual  = tk.StringVar(value=str(member.get("quality", 7))      if member else "7")
        self.v_coll  = tk.StringVar(value=str(member.get("collaboration", 7))if member else "7")
        self.v_com   = tk.StringVar(value=str(member.get("commits", 0))      if member else "0")

        rows = [
            ("Full Name *",       self.v_name,  0, 0, 2),
            ("Role / Position *", self.v_role,  1, 0, 2),
            ("Velocity (pts)",    self.v_vel,   2, 0, 1),
            ("Tasks This Sprint", self.v_tasks, 2, 1, 1),
            ("Code Quality 1-10", self.v_qual,  3, 0, 1),
            ("Collaboration 1-10",self.v_coll,  3, 1, 1),
            ("Commits",           self.v_com,   4, 0, 1),
        ]
        for label, var, row, col, span in rows:
            f = self.field(label, row, col, span)
            make_entry(f, textvariable=var, width=22 if span == 2 else 18).pack(fill="x", pady=2)

        self.add_buttons("Update Member" if member else "Add Member", self._save)

    def _save(self):
        name = self.v_name.get().strip()
        role = self.v_role.get().strip()
        if not name:
            messagebox.showerror("Validation", "Name is required.", parent=self)
            return
        color = MEMBER_COLORS[len(self.app.data.members) % len(MEMBER_COLORS)]
        if self.index is not None:
            color = self.app.data.members[self.index].get("color", color)

        member = {
            "name":          name,
            "role":          role,
            "velocity":      safe_int(self.v_vel.get()),
            "tasks":         safe_int(self.v_tasks.get()),
            "quality":       clamp(safe_int(self.v_qual.get(), 7), 1, 10),
            "collaboration": clamp(safe_int(self.v_coll.get(), 7), 1, 10),
            "commits":       safe_int(self.v_com.get()),
            "color":         color,
        }
        if self.index is not None:
            self.app.data.members[self.index] = member
        else:
            self.app.data.members.append(member)
        self.app.data.save()
        self.app.refresh_all()
        self.destroy()


# ─── Add / Edit Sprint Modal ───────────────────────────────────────────────
class SprintModal(ModalDialog):
    def __init__(self, parent, app, sprint=None, index=None):
        super().__init__(parent, "Edit Sprint" if sprint else "Add New Sprint", 500, 560)
        self.app   = app
        self.index = index

        bf = self.body_frame
        bf.columnconfigure(0, weight=1)
        bf.columnconfigure(1, weight=1)

        daily = ""
        if sprint and sprint.get("daily_logs"):
            daily = ", ".join(str(v) for v in sprint["daily_logs"])

        self.v_name   = tk.StringVar(value=sprint.get("name", "")         if sprint else "")
        self.v_total  = tk.StringVar(value=str(sprint.get("total_points", "")) if sprint else "")
        self.v_plan   = tk.StringVar(value=str(sprint.get("planned", ""))  if sprint else "")
        self.v_done   = tk.StringVar(value=str(sprint.get("completed", ""))if sprint else "")
        self.v_bugs   = tk.StringVar(value=str(sprint.get("bugs", 0))      if sprint else "0")
        self.v_days   = tk.StringVar(value=str(sprint.get("days", 10))     if sprint else "10")
        self.v_daily  = tk.StringVar(value=daily)

        for label, var, row, col, span in [
            ("Sprint Name *",          self.v_name,  0, 0, 2),
            ("Total Story Points",     self.v_total, 1, 0, 1),
            ("Sprint Duration (days)", self.v_days,  1, 1, 1),
            ("Planned Points",         self.v_plan,  2, 0, 1),
            ("Completed Points",       self.v_done,  2, 1, 1),
            ("Bugs Found",             self.v_bugs,  3, 0, 1),
        ]:
            f = self.field(label, row, col, span)
            make_entry(f, textvariable=var, width=20 if span == 2 else 16).pack(fill="x", pady=2)

        # Daily logs textarea
        f2 = self.field("Daily Remaining Points (comma-separated)", 4, 0, 2)
        self.daily_txt = tk.Text(f2, height=3, bg=BG3, fg=TXT,
                                  insertbackground=TXT, relief="flat",
                                  font=("Consolas", 10), bd=0,
                                  highlightthickness=1, highlightbackground=BORDER2)
        self.daily_txt.pack(fill="x", pady=2)
        self.daily_txt.insert("1.0", daily)
        tk.Label(f2, text="e.g.  60, 52, 45, 38, 30, 22, 14, 7, 2, 0  (Day 0 = sprint start)",
                 font=("Consolas", 8), bg=CARD2, fg=MUTED).pack(anchor="w")

        self.add_buttons("Update Sprint" if sprint else "Add Sprint", self._save)

    def _save(self):
        name = self.v_name.get().strip()
        if not name:
            messagebox.showerror("Validation", "Sprint name is required.", parent=self)
            return
        raw_daily = self.daily_txt.get("1.0", "end").strip()
        daily_logs = []
        if raw_daily:
            for part in raw_daily.split(","):
                v = part.strip()
                if v.lstrip("-").isdigit():
                    daily_logs.append(int(v))

        sprint = {
            "name":         name,
            "total_points": safe_int(self.v_total.get()),
            "planned":      safe_int(self.v_plan.get()),
            "completed":    safe_int(self.v_done.get()),
            "bugs":         safe_int(self.v_bugs.get()),
            "days":         max(1, safe_int(self.v_days.get(), 10)),
            "daily_logs":   daily_logs,
        }
        if self.index is not None:
            self.app.data.sprints[self.index] = sprint
        else:
            self.app.data.sprints.append(sprint)
            self.app.data.active_sprint = name
        self.app.data.save()
        self.app.refresh_all()
        self.destroy()


# ─── Log Daily Progress Modal ──────────────────────────────────────────────
class LogDayModal(ModalDialog):
    def __init__(self, parent, app, sprint):
        super().__init__(parent, f"Log Daily Progress — {sprint['name']}", 400, 280)
        self.app    = app
        self.sprint = sprint

        bf = self.body_frame
        bf.columnconfigure(0, weight=1)

        self.v_day  = tk.StringVar()
        self.v_rem  = tk.StringVar()

        f1 = self.field(f"Day Number (0 – {sprint['days']})", 0, 0, 1)
        make_entry(f1, textvariable=self.v_day).pack(fill="x", pady=2)

        f2 = self.field("Remaining Story Points", 1, 0, 1)
        make_entry(f2, textvariable=self.v_rem).pack(fill="x", pady=2)

        self.add_buttons("Log Day", self._save)

    def _save(self):
        day = safe_int(self.v_day.get(), -1)
        rem = safe_int(self.v_rem.get(), -1)
        if day < 0 or rem < 0:
            messagebox.showerror("Validation", "Enter valid day and remaining points.", parent=self)
            return
        idx = next((i for i, s in enumerate(self.app.data.sprints)
                    if s["name"] == self.sprint["name"]), None)
        if idx is None:
            return
        logs = list(self.app.data.sprints[idx].get("daily_logs", []))
        while len(logs) <= day:
            logs.append(0)
        logs[day] = rem
        self.app.data.sprints[idx]["daily_logs"] = logs
        self.app.data.save()
        self.app.refresh_all()
        self.destroy()


# ─── Add / Edit Backlog Modal ──────────────────────────────────────────────
class BacklogModal(ModalDialog):
    def __init__(self, parent, app, item=None, index=None):
        super().__init__(parent, "Edit Backlog Item" if item else "Add Backlog Item", 480, 460)
        self.app   = app
        self.index = index

        bf = self.body_frame
        bf.columnconfigure(0, weight=1)
        bf.columnconfigure(1, weight=1)

        auto_id = f"SL-{len(self.app.data.backlog)+1:03d}"
        self.v_id       = tk.StringVar(value=item.get("id", auto_id)       if item else auto_id)
        self.v_title    = tk.StringVar(value=item.get("title", "")         if item else "")
        self.v_priority = tk.StringVar(value=item.get("priority", "MEDIUM")if item else "MEDIUM")
        self.v_status   = tk.StringVar(value=item.get("status", "To Do")   if item else "To Do")
        self.v_points   = tk.StringVar(value=str(item.get("points", ""))   if item else "")
        self.v_assignee = tk.StringVar(value=item.get("assignee", "")      if item else "")

        f_id = self.field("Item ID", 0, 0, 1)
        make_entry(f_id, textvariable=self.v_id, width=14).pack(fill="x", pady=2)

        f_t = self.field("Title *", 0, 1, 1)
        make_entry(f_t, textvariable=self.v_title, width=22).pack(fill="x", pady=2)

        f_p = self.field("Priority", 1, 0, 1)
        make_combobox(f_p, ["HIGH", "MEDIUM", "LOW"],
                      textvariable=self.v_priority, width=16).pack(fill="x", pady=2)
        self.v_priority.set(item.get("priority", "MEDIUM") if item else "MEDIUM")

        f_s = self.field("Status", 1, 1, 1)
        make_combobox(f_s, ["To Do", "In Progress", "Done", "Blocked"],
                      textvariable=self.v_status, width=16).pack(fill="x", pady=2)
        self.v_status.set(item.get("status", "To Do") if item else "To Do")

        f_pts = self.field("Story Points", 2, 0, 1)
        make_entry(f_pts, textvariable=self.v_points, width=14).pack(fill="x", pady=2)

        f_a = self.field("Assignee", 2, 1, 1)
        names = ["— Unassigned —"] + [m["name"] for m in self.app.data.members]
        make_combobox(f_a, names, textvariable=self.v_assignee, width=20).pack(fill="x", pady=2)
        self.v_assignee.set(item.get("assignee", "— Unassigned —") if item else "— Unassigned —")

        self.add_buttons("Update Item" if item else "Add Item", self._save)

    def _save(self):
        title = self.v_title.get().strip()
        if not title:
            messagebox.showerror("Validation", "Title is required.", parent=self)
            return
        assignee = self.v_assignee.get()
        if assignee == "— Unassigned —":
            assignee = ""
        item = {
            "id":       self.v_id.get().strip() or f"SL-{len(self.app.data.backlog)+1:03d}",
            "title":    title,
            "priority": self.v_priority.get(),
            "status":   self.v_status.get(),
            "points":   safe_int(self.v_points.get()),
            "assignee": assignee,
        }
        if self.index is not None:
            self.app.data.backlog[self.index] = item
        else:
            self.app.data.backlog.append(item)
        self.app.data.save()
        self.app.refresh_all()
        self.destroy()


# ─── PSP Log Modal ─────────────────────────────────────────────────────────
class PSPModal(ModalDialog):
    def __init__(self, parent, app):
        super().__init__(parent, "Log PSP Time Entry", 480, 460)
        self.app = app

        bf = self.body_frame
        bf.columnconfigure(0, weight=1)
        bf.columnconfigure(1, weight=1)

        self.v_member  = tk.StringVar()
        self.v_date    = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.v_phase   = tk.StringVar(value="Implementation")
        self.v_task    = tk.StringVar()
        self.v_planned = tk.StringVar()
        self.v_actual  = tk.StringVar()

        names = [m["name"] for m in self.app.data.members] or ["— Add members first —"]

        f_m = self.field("Team Member *", 0, 0, 1)
        make_combobox(f_m, names, textvariable=self.v_member, width=20).pack(fill="x", pady=2)
        if names:
            self.v_member.set(names[0])

        f_d = self.field("Date (YYYY-MM-DD)", 0, 1, 1)
        make_entry(f_d, textvariable=self.v_date, width=16).pack(fill="x", pady=2)

        f_ph = self.field("Phase", 1, 0, 1)
        phases = ["Design", "Implementation", "Testing", "Review", "Planning", "Documentation"]
        make_combobox(f_ph, phases, textvariable=self.v_phase, width=20).pack(fill="x", pady=2)
        self.v_phase.set("Implementation")

        f_t = self.field("Task Description", 1, 1, 1)
        make_entry(f_t, textvariable=self.v_task, width=20).pack(fill="x", pady=2)

        f_pl = self.field("Planned Time (minutes)", 2, 0, 1)
        make_entry(f_pl, textvariable=self.v_planned, width=16).pack(fill="x", pady=2)

        f_ac = self.field("Actual Time (minutes)", 2, 1, 1)
        make_entry(f_ac, textvariable=self.v_actual, width=16).pack(fill="x", pady=2)

        self.add_buttons("Log Time", self._save)

    def _save(self):
        member = self.v_member.get().strip()
        date   = self.v_date.get().strip()
        if not member or not date:
            messagebox.showerror("Validation", "Member and date are required.", parent=self)
            return
        entry = {
            "member":  member,
            "date":    date,
            "phase":   self.v_phase.get(),
            "task":    self.v_task.get().strip(),
            "planned": safe_int(self.v_planned.get()),
            "actual":  safe_int(self.v_actual.get()),
        }
        self.app.data.psp_logs.append(entry)
        self.app.data.save()
        self.app.refresh_all()
        self.destroy()


# ─── Canvas Charts ─────────────────────────────────────────────────────────
class ChartCanvas(tk.Canvas):
    def __init__(self, parent, **kw):
        kw.setdefault("bg", CARD)
        kw.setdefault("highlightthickness", 0)
        super().__init__(parent, **kw)
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        self.after_idle(self.redraw)

    def redraw(self):
        pass  # Override


class VelocityChart(ChartCanvas):
    def __init__(self, parent, data, **kw):
        super().__init__(parent, **kw)
        self.data = data

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 50 or h < 50:
            return
        sprints = self.data.sprints
        if not sprints:
            self.create_text(w // 2, h // 2, text="No sprint data yet.\nAdd sprints to see velocity.",
                             fill=MUTED, font=("Consolas", 10), justify="center")
            return
        pad_l, pad_r, pad_t, pad_b = 44, 16, 24, 36
        max_val = max(max(s.get("planned", 0), s.get("completed", 0)) for s in sprints)
        max_val = max(max_val, 10)
        n = len(sprints)
        slot_w = (w - pad_l - pad_r) / n
        bar_w  = max(4, min(slot_w * 0.35, 28))
        step   = max(1, math.ceil(max_val / 5))

        # Grid lines
        for v in range(0, max_val + step, step):
            y = h - pad_b - (v / max_val) * (h - pad_t - pad_b)
            self.create_line(pad_l, y, w - pad_r, y, fill=BORDER, dash=(2, 5))
            self.create_text(pad_l - 6, y, text=str(v), anchor="e",
                             fill=MUTED, font=("Consolas", 8))

        # Bars
        for i, sp in enumerate(sprints):
            x = pad_l + i * slot_w + slot_w / 2
            bh1 = (sp.get("planned", 0) / max_val) * (h - pad_t - pad_b)
            bh2 = (sp.get("completed", 0) / max_val) * (h - pad_t - pad_b)
            # Planned bar
            self.create_rectangle(x - bar_w - 2, h - pad_b - bh1,
                                   x - 2, h - pad_b,
                                   fill="#4F8EFF33", outline=A1, width=1)
            # Completed bar
            self.create_rectangle(x + 2, h - pad_b - bh2,
                                   x + bar_w + 2, h - pad_b,
                                   fill=A2, outline="")
            label = sp["name"][:6]
            self.create_text(x, h - pad_b + 14, text=label,
                             fill=MUTED, font=("Consolas", 8))

        # Legend
        self.create_rectangle(w - 120, 8, w - 106, 18, fill="#4F8EFF33", outline=A1, width=1)
        self.create_text(w - 103, 13, text="Planned", anchor="w", fill=MUTED, font=("Consolas", 8))
        self.create_rectangle(w - 50, 8, w - 36, 18, fill=A2, outline="")
        self.create_text(w - 33, 13, text="Done", anchor="w", fill=MUTED, font=("Consolas", 8))


class BurndownChart(ChartCanvas):
    def __init__(self, parent, data, **kw):
        super().__init__(parent, **kw)
        self.data = data

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 80 or h < 80:
            return

        sprint = None
        for s in self.data.sprints:
            if s["name"] == self.data.active_sprint:
                sprint = s
                break
        if not sprint:
            if self.data.sprints:
                sprint = self.data.sprints[-1]
        if not sprint:
            self.create_text(w // 2, h // 2,
                             text="No sprint selected.\nAdd a sprint to see burndown.",
                             fill=MUTED, font=("Consolas", 10), justify="center")
            return

        pad_l, pad_r, pad_t, pad_b = 50, 24, 32, 44
        total  = sprint.get("total_points", 0) or 60
        days   = sprint.get("days", 10) or 10
        max_v  = math.ceil(total / 10) * 10 + 10

        def px(d): return pad_l + d * (w - pad_l - pad_r) / days
        def py(v): return h - pad_b - (v / max_v) * (h - pad_t - pad_b)

        step = max(1, math.ceil(max_v / 6))
        for v in range(0, max_v + 1, step):
            y = py(v)
            self.create_line(pad_l, y, w - pad_r, y, fill=BORDER, dash=(3, 5))
            self.create_text(pad_l - 8, y, text=str(v), anchor="e",
                             fill=MUTED, font=("Consolas", 8))
        for d in range(days + 1):
            x = px(d)
            self.create_line(x, pad_t, x, h - pad_b, fill=BORDER, dash=(3, 5))
            self.create_text(x, h - pad_b + 14, text=f"D{d}",
                             fill=MUTED, font=("Consolas", 7))

        # Ideal line
        self.create_line(px(0), py(total), px(days), py(0),
                         fill=MUTED2, dash=(8, 5), width=2)

        # Actual line
        logs = sprint.get("daily_logs", [])
        if len(logs) > 1:
            points = [(px(i), py(v)) for i, v in enumerate(logs)]
            for i in range(len(points) - 1):
                self.create_line(points[i][0], points[i][1],
                                  points[i+1][0], points[i+1][1],
                                  fill=A3, width=3)
            for i, (x, y) in enumerate(points):
                self.create_oval(x - 5, y - 5, x + 5, y + 5,
                                  fill=A3, outline=CARD, width=2)
                if i == len(points) - 1:
                    self.create_text(x + 10, y - 10, text=f"{logs[i]}pts",
                                     fill=A3, font=("Consolas", 8), anchor="w")

        # Scope creep annotation
        if len(logs) > 3:
            ideal_at = total * (1 - len(logs) / (days + 1))
            if logs[-1] > ideal_at * 1.15:
                x = px(len(logs) - 1)
                y = py(logs[-1])
                self.create_text(x, y - 18, text="⚠ Behind Schedule",
                                 fill=WARNING, font=("Consolas", 8, "bold"))

        # Labels
        self.create_text(w // 2, 14,
                         text=f"Burndown — {sprint['name']}  |  {total} pts over {days} days",
                         fill=TXT, font=("Consolas", 9, "bold"))
        self.create_line(w - 160, 20, w - 140, 20, fill=MUTED2, dash=(6, 4), width=2)
        self.create_text(w - 136, 20, text="Ideal", anchor="w", fill=MUTED2, font=("Consolas", 8))
        self.create_line(w - 90, 20, w - 70, 20, fill=A3, width=2)
        self.create_text(w - 66, 20, text="Actual", anchor="w", fill=A3, font=("Consolas", 8))


class RadarChart(ChartCanvas):
    def __init__(self, parent, data, **kw):
        super().__init__(parent, **kw)
        self.data = data

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 80 or h < 80:
            return

        members = self.data.members
        if not members:
            self.create_text(w // 2, h // 2,
                             text="No team members.\nAdd members to see radar.",
                             fill=MUTED, font=("Consolas", 10), justify="center")
            return

        axes  = ["Velocity", "Tasks", "Quality", "Collab", "Commits"]
        n     = len(axes)
        cx, cy = w // 2, h // 2 + 8
        R     = min(cx, cy) - 44
        colors = [A1, A2, A3, A4, SUCCESS]

        def angle(i): return (i / n) * 2 * math.pi - math.pi / 2
        def pt(r, i): return (cx + r * math.cos(angle(i)), cy + r * math.sin(angle(i)))

        # Grid rings
        for lvl in range(1, 6):
            pts = [pt(R * lvl / 5, i) for i in range(n)]
            for i in range(n):
                self.create_line(pts[i][0], pts[i][1],
                                  pts[(i+1)%n][0], pts[(i+1)%n][1],
                                  fill=BORDER, width=1)

        # Axes
        for i in range(n):
            x, y = pt(R, i)
            self.create_line(cx, cy, x, y, fill=BORDER, width=1)
            lx, ly = pt(R + 22, i)
            self.create_text(lx, ly, text=axes[i],
                             fill=MUTED2, font=("Consolas", 8), justify="center")

        # Member polygons
        for mi, m in enumerate(members[:4]):
            vals = [
                clamp(m.get("velocity", 0) / 60, 0, 1),
                clamp(m.get("tasks", 0) / 15, 0, 1),
                clamp(m.get("quality", 5) / 10, 0, 1),
                clamp(m.get("collaboration", 5) / 10, 0, 1),
                clamp(m.get("commits", 0) / 50, 0, 1),
            ]
            col = colors[mi % len(colors)]
            pts = [pt(R * v, i) for i, v in enumerate(vals)]
            flat = []
            for x, y in pts:
                flat += [x, y]
            flat += [pts[0][0], pts[0][1]]
            if len(flat) >= 4:
                self.create_polygon(*flat, fill=col + "22", outline=col, width=2)

        # Legend
        for i, m in enumerate(members[:4]):
            col = colors[i % len(colors)]
            x0 = 10 + i * 110
            self.create_oval(x0, h - 18, x0 + 10, h - 8, fill=col, outline="")
            self.create_text(x0 + 14, h - 13, text=m["name"][:12],
                             fill=col, font=("Consolas", 8), anchor="w")


class ProgressBar(tk.Canvas):
    """Thin animated horizontal progress bar."""
    def __init__(self, parent, color=A1, **kw):
        kw.setdefault("height", 5)
        kw.setdefault("bg", BORDER)
        kw.setdefault("highlightthickness", 0)
        super().__init__(parent, **kw)
        self.color = color
        self._pct  = 0
        self.bind("<Configure>", lambda e: self._draw())

    def set_pct(self, pct):
        self._pct = clamp(pct, 0, 1)
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w and h:
            self.create_rectangle(0, 0, int(w * self._pct), h,
                                   fill=self.color, outline="")


# ─── Scrollable Frame helper ───────────────────────────────────────────────
class ScrollFrame(tk.Frame):
    def __init__(self, parent, bg=BG, **kw):
        super().__init__(parent, bg=bg, **kw)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.sb     = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner  = tk.Frame(self.canvas, bg=bg)
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.sb.set)
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(self.win_id, width=e.width))
        self.canvas.pack(side="left", fill="both", expand=True)
        self.sb.pack(side="right", fill="y")
        self.inner.bind("<MouseWheel>",
                        lambda e: self.canvas.yview_scroll(-1*(1 if e.delta>0 else -1), "units"))
        self.canvas.bind("<MouseWheel>",
                         lambda e: self.canvas.yview_scroll(-1*(1 if e.delta>0 else -1), "units"))


# ─── Page: Dashboard ───────────────────────────────────────────────────────
class DashboardPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # KPI row
        self.kpi_row = make_frame(self, bg=BG)
        self.kpi_row.pack(fill="x", pady=(0, 14))

        # Charts row
        charts = make_frame(self, bg=BG)
        charts.pack(fill="both", expand=True)
        charts.columnconfigure(0, weight=3)
        charts.columnconfigure(1, weight=2)
        charts.rowconfigure(0, weight=1)

        left = make_frame(charts, bg=CARD)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        make_label(left, "Sprint Velocity — Planned vs Completed",
                   size=11, bold=True, bg=CARD).pack(anchor="w", padx=14, pady=(12, 4))
        self.vel_chart = VelocityChart(left, self.app.data,
                                        bg=CARD, height=220)
        self.vel_chart.pack(fill="both", expand=True, padx=8, pady=(0, 10))

        right = make_frame(charts, bg=CARD)
        right.grid(row=0, column=1, sticky="nsew")
        make_label(right, "Backlog Distribution",
                   size=11, bold=True, bg=CARD).pack(anchor="w", padx=14, pady=(12, 4))
        self.dist_frame = make_frame(right, bg=CARD)
        self.dist_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    def refresh(self):
        # Rebuild KPI cards
        for w in self.kpi_row.winfo_children():
            w.destroy()

        data = self.app.data
        sprints = data.sprints
        backlog = data.backlog
        members = data.members

        total_pts  = sum(b.get("points", 0) for b in backlog)
        done_pts   = sum(b.get("points", 0) for b in backlog if b["status"] == "Done")
        avg_vel    = round(avg([s.get("completed", 0) for s in sprints])) if sprints else 0
        total_bugs = sum(s.get("bugs", 0) for s in sprints)
        def_dens   = f"{total_bugs/len(sprints):.1f}" if sprints else "—"
        util       = round(avg([clamp(m.get("velocity", 0) / 60 * 100, 0, 100)
                                 for m in members])) if members else 0

        kpis = [
            ("Total Story Points", str(total_pts),         A1,      f"{done_pts} completed"),
            ("Avg Sprint Velocity",str(avg_vel) if avg_vel else "—", A2, f"{len(sprints)} sprints"),
            ("Defect Density",     def_dens,                A3,      "bugs/sprint avg"),
            ("Team Utilization",   f"{util}%" if util else "—", SUCCESS, f"{len(members)} members"),
        ]
        for i, (label, val, color, sub) in enumerate(kpis):
            card = make_frame(self.kpi_row, bg=CARD)
            card.grid(row=0, column=i, sticky="nsew", padx=6)
            self.kpi_row.columnconfigure(i, weight=1)
            make_label(card, label, size=9, color=MUTED2, bg=CARD).pack(anchor="w", padx=14, pady=(12, 2))
            make_label(card, val, size=24, bold=True, color=color, bg=CARD,
                       font_name="Consolas").pack(anchor="w", padx=14)
            make_label(card, sub, size=9, color=MUTED, bg=CARD).pack(anchor="w", padx=14, pady=(2, 12))
            # Bottom border
            tk.Frame(card, bg=color, height=2).pack(fill="x", side="bottom")

        # Backlog distribution bars
        for w in self.dist_frame.winfo_children():
            w.destroy()
        done_c = sum(1 for b in backlog if b["status"] == "Done")
        prog_c = sum(1 for b in backlog if b["status"] == "In Progress")
        todo_c = sum(1 for b in backlog if b["status"] == "To Do")
        blk_c  = sum(1 for b in backlog if b["status"] == "Blocked")
        total  = len(backlog) or 1

        for label, count, color in [("Done", done_c, SUCCESS),
                                      ("In Progress", prog_c, A1),
                                      ("To Do", todo_c, MUTED2),
                                      ("Blocked", blk_c, DANGER)]:
            row = make_frame(self.dist_frame, bg=CARD)
            row.pack(fill="x", pady=5)
            top = make_frame(row, bg=CARD)
            top.pack(fill="x")
            make_label(top, label, size=10, color=MUTED2, bg=CARD).pack(side="left")
            make_label(top, str(count), size=10, color=color, bg=CARD,
                       font_name="Consolas").pack(side="right")
            pb = ProgressBar(row, color=color)
            pb.pack(fill="x", pady=(3, 0))
            pb.update_idletasks()
            pb.set_pct(count / total)

        if not backlog:
            make_label(self.dist_frame, "No backlog items yet.\nAdd items in the Backlog tab.",
                       size=10, color=MUTED, bg=CARD).pack(expand=True)

        self.vel_chart.redraw()


# ─── Page: Burndown ────────────────────────────────────────────────────────
class BurndownPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # Sprint selector tabs area
        self.tab_bar = make_frame(self, bg=BG)
        self.tab_bar.pack(fill="x", pady=(0, 10))

        # Stat cards
        self.stat_row = make_frame(self, bg=BG)
        self.stat_row.pack(fill="x", pady=(0, 10))

        # Burndown canvas card
        card = make_frame(self, bg=CARD)
        card.pack(fill="both", expand=True)
        self.burndown = BurndownChart(card, self.app.data, bg=CARD)
        self.burndown.pack(fill="both", expand=True, padx=8, pady=8)

        # Sprint list
        self.list_card = make_frame(self, bg=CARD)
        self.list_card.pack(fill="x", pady=(10, 0))
        make_label(self.list_card, "All Sprints", size=11, bold=True, bg=CARD
                   ).pack(anchor="w", padx=14, pady=(10, 4))
        separator(self.list_card, bg=BORDER).pack(fill="x")
        self.sprint_list = make_frame(self.list_card, bg=CARD)
        self.sprint_list.pack(fill="x")

    def refresh(self):
        # Tabs
        for w in self.tab_bar.winfo_children():
            w.destroy()
        make_label(self.tab_bar, "Sprints:", size=9, color=MUTED2, bg=BG).pack(side="left", padx=(0, 8))
        for sp in self.app.data.sprints:
            active = sp["name"] == self.app.data.active_sprint or (
                not self.app.data.active_sprint and sp == self.app.data.sprints[-1])
            btn = tk.Button(
                self.tab_bar, text=sp["name"],
                bg=A1D if active else CARD,
                fg=TXT if active else MUTED2,
                relief="flat", bd=0,
                font=("Consolas", 9, "bold" if active else "normal"),
                padx=10, pady=5,
                highlightthickness=1,
                highlightbackground=A1 if active else BORDER,
                cursor="hand2",
                command=lambda n=sp["name"]: self._select(n)
            )
            btn.pack(side="left", padx=3)

        # Stat cards
        for w in self.stat_row.winfo_children():
            w.destroy()
        self.stat_row.columnconfigure(0, weight=1)
        self.stat_row.columnconfigure(1, weight=1)
        self.stat_row.columnconfigure(2, weight=1)

        sprint = self._active_sprint()
        vals = [
            ("Total Points",  sprint.get("total_points", "—") if sprint else "—", A1),
            ("Completed",     sprint.get("completed", "—")     if sprint else "—", SUCCESS),
            ("Bugs Found",    sprint.get("bugs", "—")           if sprint else "—", A3),
        ]
        for i, (label, val, color) in enumerate(vals):
            c = make_frame(self.stat_row, bg=CARD)
            c.grid(row=0, column=i, sticky="nsew", padx=5)
            make_label(c, label, size=9, color=MUTED2, bg=CARD).pack(anchor="w", padx=12, pady=(10, 2))
            make_label(c, str(val), size=22, bold=True, color=color, bg=CARD,
                       font_name="Consolas").pack(anchor="w", padx=12, pady=(0, 10))

        # Sprint list
        for w in self.sprint_list.winfo_children():
            w.destroy()
        for i, sp in enumerate(self.app.data.sprints):
            eff = ""
            if sp.get("planned"):
                e = round(min(sp.get("completed", 0), sp["planned"]) / sp["planned"] * 100)
                eff = f"  {e}% efficiency"
            row = make_frame(self.sprint_list, bg=CARD)
            row.pack(fill="x")
            make_label(row, sp["name"], size=10, color=A1, bg=CARD,
                       font_name="Consolas").pack(side="left", padx=(14, 0))
            make_label(row, f"  Planned: {sp.get('planned',0)}  Done: {sp.get('completed',0)}  Bugs: {sp.get('bugs',0)}{eff}",
                       size=9, color=MUTED2, bg=CARD).pack(side="left")
            make_button(row, "Edit", lambda i=i: self._edit_sprint(i),
                        color=A1, small=True).pack(side="right", padx=4, pady=6)
            make_button(row, "Del", lambda i=i: self._del_sprint(i),
                        color=DANGER, small=True).pack(side="right", pady=6)
            separator(self.sprint_list, bg=BORDER).pack(fill="x")

        if not self.app.data.sprints:
            make_label(self.sprint_list, "No sprints yet. Click '+ New Sprint' above.",
                       size=10, color=MUTED, bg=CARD).pack(padx=14, pady=14)

        self.burndown.redraw()

    def _active_sprint(self):
        for s in self.app.data.sprints:
            if s["name"] == self.app.data.active_sprint:
                return s
        return self.app.data.sprints[-1] if self.app.data.sprints else None

    def _select(self, name):
        self.app.data.active_sprint = name
        self.app.data.save()
        self.refresh()

    def _edit_sprint(self, i):
        SprintModal(self.app, self.app, self.app.data.sprints[i], i)

    def _del_sprint(self, i):
        if messagebox.askyesno("Confirm", f"Delete sprint '{self.app.data.sprints[i]['name']}'?"):
            self.app.data.sprints.pop(i)
            self.app.data.save()
            self.app.refresh_all()


# ─── Page: Team ────────────────────────────────────────────────────────────
class TeamPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        self.cards_row = make_frame(self, bg=BG)
        self.cards_row.pack(fill="x", pady=(0, 14))

        card = make_frame(self, bg=CARD)
        card.pack(fill="both", expand=True)
        make_label(card, "Team Skill Radar",
                   size=11, bold=True, bg=CARD).pack(anchor="w", padx=14, pady=(12, 4))
        self.radar = RadarChart(card, self.app.data, bg=CARD)
        self.radar.pack(fill="both", expand=True, padx=8, pady=(0, 10))

    def refresh(self):
        for w in self.cards_row.winfo_children():
            w.destroy()

        members = self.app.data.members
        if not members:
            make_label(self.cards_row, "No team members yet. Click '+ Add Member' above.",
                       size=11, color=MUTED, bg=BG).pack(padx=8, pady=20)
        else:
            for i, m in enumerate(members):
                col = m.get("color", MEMBER_COLORS[i % len(MEMBER_COLORS)])
                card = make_frame(self.cards_row, bg=CARD)
                card.grid(row=0, column=i, sticky="nsew", padx=6)
                self.cards_row.columnconfigure(i, weight=1)

                # Avatar
                av = tk.Canvas(card, bg=CARD, width=48, height=48, highlightthickness=0)
                av.pack(pady=(12, 0))
                av.create_oval(4, 4, 44, 44, fill=col + "33", outline=col, width=2)
                av.create_text(24, 24, text=m["name"][0].upper(),
                               font=("Consolas", 16, "bold"), fill=col)

                make_label(card, m["name"], size=10, bold=True, bg=CARD).pack(pady=(4, 0))
                make_label(card, m.get("role", "No role"), size=9, color=MUTED2, bg=CARD).pack()
                separator(card, bg=BORDER).pack(fill="x", padx=10, pady=8)

                for label, val, mx, color in [
                    ("Velocity",  m.get("velocity", 0), 60, col),
                    ("Quality",   m.get("quality", 0),  10, A2),
                    ("Collab",    m.get("collaboration", 0), 10, A4),
                ]:
                    row = make_frame(card, bg=CARD)
                    row.pack(fill="x", padx=12, pady=2)
                    make_label(row, label, size=8, color=MUTED2, bg=CARD).pack(side="left")
                    make_label(row, str(val), size=8, color=color, bg=CARD,
                               font_name="Consolas").pack(side="right")
                    pb = ProgressBar(card, color=color, height=4)
                    pb.pack(fill="x", padx=12, pady=(0, 2))
                    pb.update_idletasks()
                    pb.set_pct(val / mx if mx else 0)

                make_label(card, f"Tasks: {m.get('tasks',0)}  Commits: {m.get('commits',0)}",
                           size=8, color=MUTED, bg=CARD).pack(pady=(6, 2))

                btn_row = make_frame(card, bg=CARD)
                btn_row.pack(pady=(4, 12))
                make_button(btn_row, "Edit", lambda i=i: self._edit(i),
                            color=A1, small=True).pack(side="left", padx=4)
                make_button(btn_row, "Remove", lambda i=i: self._del(i),
                            color=DANGER, small=True).pack(side="left")

        self.radar.redraw()

    def _edit(self, i):
        MemberModal(self.app, self.app, self.app.data.members[i], i)

    def _del(self, i):
        name = self.app.data.members[i]["name"]
        if messagebox.askyesno("Confirm", f"Remove '{name}' from team?"):
            self.app.data.members.pop(i)
            self.app.data.save()
            self.app.refresh_all()


# ─── Page: Backlog ─────────────────────────────────────────────────────────
class BacklogPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app    = app
        self.filter = tk.StringVar(value="All")
        self._build()

    def _build(self):
        # Filter bar
        fbar = make_frame(self, bg=BG)
        fbar.pack(fill="x", pady=(0, 10))
        make_label(fbar, "Filter:", size=9, color=MUTED2, bg=BG).pack(side="left", padx=(0, 6))
        for label in ["All", "To Do", "In Progress", "Done", "Blocked"]:
            btn = tk.Button(fbar, text=label,
                            bg=CARD, fg=MUTED2, relief="flat", bd=0,
                            font=("Consolas", 9), padx=10, pady=5,
                            cursor="hand2",
                            highlightthickness=1, highlightbackground=BORDER,
                            activebackground=A1D, activeforeground=TXT,
                            command=lambda l=label: self._set_filter(l))
            btn.pack(side="left", padx=3)
            if label == "All":
                btn.configure(bg=A1D, fg=TXT, highlightbackground=A1)

        # Summary cards
        self.summary_row = make_frame(self, bg=BG)
        self.summary_row.pack(fill="x", pady=(0, 10))

        # Table
        self.scroll = ScrollFrame(self, bg=BG)
        self.scroll.pack(fill="both", expand=True)
        self.table_frame = self.scroll.inner

    def _set_filter(self, label):
        self.filter.set(label)
        self.refresh()

    def refresh(self):
        # Summary cards
        for w in self.summary_row.winfo_children():
            w.destroy()
        backlog = self.app.data.backlog
        for i, (label, color) in enumerate([("HIGH", DANGER), ("MEDIUM", WARNING), ("LOW", A2)]):
            cnt = sum(1 for b in backlog if b.get("priority") == label)
            c = make_frame(self.summary_row, bg=CARD)
            c.grid(row=0, column=i, sticky="nsew", padx=5)
            self.summary_row.columnconfigure(i, weight=1)
            make_label(c, label, size=9, color=color, bg=CARD,
                       font_name="Consolas").pack(anchor="w", padx=12, pady=(10, 2))
            make_label(c, str(cnt), size=22, bold=True, color=TXT, bg=CARD,
                       font_name="Consolas").pack(anchor="w", padx=12, pady=(0, 10))

        # Table
        for w in self.table_frame.winfo_children():
            w.destroy()

        filt = self.filter.get()
        items = backlog if filt == "All" else [b for b in backlog if b["status"] == filt]

        if not items:
            make_label(self.table_frame,
                       "No items." if filt == "All" else f"No '{filt}' items.",
                       size=11, color=MUTED, bg=BG).pack(padx=20, pady=30)
            return

        # Header
        hdr = make_frame(self.table_frame, bg=CARD2)
        hdr.pack(fill="x")
        for txt, w in [("ID", 80), ("Title", 260), ("Priority", 80),
                       ("Status", 100), ("Pts", 50), ("Assignee", 130), ("", 100)]:
            make_label(hdr, txt, size=8, color=MUTED, bg=CARD2,
                       font_name="Consolas").pack(side="left", padx=6, pady=8, ipadx=w // 4)
        separator(self.table_frame, bg=BORDER).pack(fill="x")

        for idx, item in enumerate(items):
            real_idx = backlog.index(item)
            row = make_frame(self.table_frame, bg=CARD if idx % 2 == 0 else BG2)
            row.pack(fill="x")
            bg_r = CARD if idx % 2 == 0 else BG2

            make_label(row, item.get("id", ""), size=9, color=MUTED2, bg=bg_r,
                       font_name="Consolas").pack(side="left", padx=(12, 4))
            make_label(row, item.get("title", "")[:35], size=10, color=TXT,
                       bg=bg_r).pack(side="left", padx=4)

            pc = PRIORITY_COLORS.get(item.get("priority", ""), MUTED2)
            sc = STATUS_COLORS.get(item.get("status", ""), MUTED2)

            # Priority tag
            tk.Label(row, text=item.get("priority", ""),
                     font=("Consolas", 8), bg=pc + "22", fg=pc,
                     relief="flat", padx=6, pady=2).pack(side="left", padx=4)
            # Status tag
            tk.Label(row, text=item.get("status", ""),
                     font=("Consolas", 8), bg=sc + "22", fg=sc,
                     relief="flat", padx=6, pady=2).pack(side="left", padx=4)

            make_label(row, str(item.get("points", 0)), size=10, color=A1, bg=bg_r,
                       font_name="Consolas").pack(side="left", padx=4)
            make_label(row, item.get("assignee", "—")[:14], size=9, color=MUTED2,
                       bg=bg_r).pack(side="left", padx=4)

            make_button(row, "Edit", lambda ri=real_idx: self._edit(ri),
                        color=A1, small=True).pack(side="right", padx=3, pady=5)
            make_button(row, "Del", lambda ri=real_idx: self._del(ri),
                        color=DANGER, small=True).pack(side="right", pady=5)
            separator(self.table_frame, bg=BORDER).pack(fill="x")

    def _edit(self, i):
        BacklogModal(self.app, self.app, self.app.data.backlog[i], i)

    def _del(self, i):
        t = self.app.data.backlog[i]["title"]
        if messagebox.askyesno("Confirm", f"Delete '{t}'?"):
            self.app.data.backlog.pop(i)
            self.app.data.save()
            self.app.refresh_all()


# ─── Page: PSP Logs ────────────────────────────────────────────────────────
class PSPPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        self.summary_row = make_frame(self, bg=BG)
        self.summary_row.pack(fill="x", pady=(0, 12))

        self.phase_card = make_frame(self, bg=CARD)
        self.phase_card.pack(fill="x", pady=(0, 10))
        make_label(self.phase_card, "Time by Phase",
                   size=11, bold=True, bg=CARD).pack(anchor="w", padx=14, pady=(12, 4))
        self.phase_inner = make_frame(self.phase_card, bg=CARD)
        self.phase_inner.pack(fill="x", padx=14, pady=(0, 14))

        self.scroll = ScrollFrame(self, bg=BG)
        self.scroll.pack(fill="both", expand=True)
        self.table_frame = self.scroll.inner

    def refresh(self):
        logs = self.app.data.psp_logs

        # Summary
        for w in self.summary_row.winfo_children():
            w.destroy()
        total_p = sum(l.get("planned", 0) for l in logs)
        total_a = sum(l.get("actual", 0) for l in logs)
        acc = round(min(total_p, total_a) / total_p * 100) if total_p else 0
        acc_color = SUCCESS if acc >= 80 else (WARNING if acc >= 60 else DANGER)

        for i, (label, val, color) in enumerate([
            ("Total Planned", f"{total_p} min", A1),
            ("Total Actual",  f"{total_a} min", A2),
            ("Est. Accuracy", f"{acc}%" if total_p else "—", acc_color),
        ]):
            c = make_frame(self.summary_row, bg=CARD)
            c.grid(row=0, column=i, sticky="nsew", padx=5)
            self.summary_row.columnconfigure(i, weight=1)
            make_label(c, label, size=9, color=MUTED2, bg=CARD).pack(anchor="w", padx=12, pady=(10, 2))
            make_label(c, val, size=22, bold=True, color=color, bg=CARD,
                       font_name="Consolas").pack(anchor="w", padx=12, pady=(0, 10))

        # Phase bars
        for w in self.phase_inner.winfo_children():
            w.destroy()
        phases = ["Design", "Implementation", "Testing", "Review", "Planning", "Documentation"]
        for ph in phases:
            ph_logs = [l for l in logs if l.get("phase") == ph]
            if not ph_logs:
                continue
            ph_p = sum(l.get("planned", 0) for l in ph_logs)
            ph_a = sum(l.get("actual", 0) for l in ph_logs)
            row = make_frame(self.phase_inner, bg=CARD)
            row.pack(fill="x", pady=4)
            top = make_frame(row, bg=CARD)
            top.pack(fill="x")
            make_label(top, ph, size=10, bg=CARD).pack(side="left")
            col = SUCCESS if ph_a <= ph_p else DANGER
            make_label(top, f"{ph_p}m planned  {ph_a}m actual",
                       size=9, color=col, bg=CARD, font_name="Consolas").pack(side="right")
            pb = ProgressBar(row, color=col, height=5)
            pb.pack(fill="x", pady=(3, 0))
            pb.update_idletasks()
            pb.set_pct(ph_a / total_a if total_a else 0)

        # Table
        for w in self.table_frame.winfo_children():
            w.destroy()

        if not logs:
            make_label(self.table_frame,
                       "No PSP time logs yet.\nClick '+ Log Time' to record time entries.",
                       size=11, color=MUTED, bg=BG).pack(padx=20, pady=30)
            return

        hdr = make_frame(self.table_frame, bg=CARD2)
        hdr.pack(fill="x")
        for txt in ["Member", "Date", "Phase", "Task", "Planned", "Actual", "Δ", ""]:
            make_label(hdr, txt, size=8, color=MUTED, bg=CARD2,
                       font_name="Consolas").pack(side="left", padx=8, pady=8)
        separator(self.table_frame, bg=BORDER).pack(fill="x")

        for i, log in enumerate(reversed(logs)):
            real_idx = len(logs) - 1 - i
            bg_r = CARD if i % 2 == 0 else BG2
            row = make_frame(self.table_frame, bg=bg_r)
            row.pack(fill="x")

            diff = log.get("actual", 0) - log.get("planned", 0)
            diff_col = DANGER if diff > 0 else SUCCESS
            diff_str = f"+{diff}m" if diff > 0 else f"{diff}m"

            for txt, col in [
                (log.get("member", "")[:14], TXT),
                (log.get("date", ""), MUTED2),
                (log.get("phase", ""), A1),
                (log.get("task", "—")[:20], MUTED2),
                (f"{log.get('planned',0)}m", TXT),
                (f"{log.get('actual',0)}m", TXT),
                (diff_str, diff_col),
            ]:
                make_label(row, txt, size=9, color=col, bg=bg_r,
                           font_name="Consolas").pack(side="left", padx=8, pady=7)

            make_button(row, "Del", lambda ri=real_idx: self._del(ri),
                        color=DANGER, small=True).pack(side="right", padx=8, pady=5)
            separator(self.table_frame, bg=BORDER).pack(fill="x")

    def _del(self, i):
        if messagebox.askyesno("Confirm", "Delete this log entry?"):
            self.app.data.psp_logs.pop(i)
            self.app.data.save()
            self.app.refresh_all()


# ─── Main Application ──────────────────────────────────────────────────────
class SprintLensApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SprintLens Pro — Agile Sprint Analytics Dashboard")
        self.geometry("1320x800")
        self.minsize(900, 600)
        self.configure(bg=BG)

        self.data = DataStore()
        self._current_page = "Dashboard"

        self._build_ui()
        self.after(100, self.refresh_all)

    # ── Layout ────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Sidebar
        self.sidebar = make_frame(self, bg=BG2)
        self.sidebar.pack(side="left", fill="y")
        tk.Frame(self, bg=BORDER, width=1).pack(side="left", fill="y")
        self._build_sidebar()

        # Main area
        self.main_area = make_frame(self, bg=BG)
        self.main_area.pack(side="left", fill="both", expand=True)
        self._build_topbar()

        # Content frame
        self.content = make_frame(self.main_area, bg=BG)
        self.content.pack(fill="both", expand=True, padx=20, pady=(12, 20))

        # Pages
        self.pages = {
            "Dashboard": DashboardPage(self.content, self),
            "Burndown":  BurndownPage(self.content, self),
            "Team":      TeamPage(self.content, self),
            "Backlog":   BacklogPage(self.content, self),
            "PSP Logs":  PSPPage(self.content, self),
        }
        for page in self.pages.values():
            page.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._switch_page("Dashboard")

    def _build_sidebar(self):
        sb = self.sidebar

        # Logo
        logo = make_frame(sb, bg=BG2)
        logo.pack(fill="x", pady=20, padx=0)
        tk.Label(logo, text="⚡", font=("Consolas", 26), bg=BG2, fg=A1).pack()
        tk.Label(logo, text="SprintLens", font=("Consolas", 14, "bold"),
                 bg=BG2, fg=TXT).pack()
        tk.Label(logo, text="AGILE ANALYTICS", font=("Consolas", 7),
                 bg=BG2, fg=MUTED).pack()

        separator(sb, bg=BORDER).pack(fill="x", padx=14)

        # Nav buttons
        self.nav_btns = {}
        nav = [
            ("Dashboard", "◈  Dashboard"),
            ("Burndown",  "⟍  Burndown"),
            ("Team",      "⬡  Team"),
            ("Backlog",   "☰  Backlog"),
            ("PSP Logs",  "⏱  PSP Logs"),
        ]
        for name, label in nav:
            btn = tk.Button(
                sb, text=label, anchor="w",
                font=("Consolas", 11), bg=BG2, fg=MUTED2,
                bd=0, relief="flat", padx=18, pady=11, cursor="hand2",
                activebackground=A1D, activeforeground=TXT,
                command=lambda n=name: self._switch_page(n),
                width=16,
            )
            btn.pack(fill="x")
            self.nav_btns[name] = btn

        separator(sb, bg=BORDER).pack(fill="x", padx=14, pady=8, side="bottom")

        # Status footer
        self.status_label = tk.Label(sb, text="● No active sprint",
                                      font=("Consolas", 8), bg=BG2, fg=MUTED)
        self.status_label.pack(side="bottom", pady=2)
        self.team_label = tk.Label(sb, text="0 members · 0 items",
                                    font=("Consolas", 8), bg=BG2, fg=MUTED)
        self.team_label.pack(side="bottom", pady=2)

    def _build_topbar(self):
        bar = make_frame(self.main_area, bg=CARD)
        bar.pack(fill="x", side="top")
        tk.Frame(self.main_area, bg=BORDER, height=1).pack(fill="x", side="top")

        self.page_title = tk.Label(bar, text="Dashboard",
                                    font=("Consolas", 13, "bold"),
                                    bg=CARD, fg=TXT)
        self.page_title.pack(side="left", padx=20, pady=12)

        tk.Label(bar, text="SprintLens Pro  ·  Agile Analytics Dashboard",
                 font=("Consolas", 9), bg=CARD, fg=MUTED).pack(side="left", padx=4)

        # Action buttons (change with page)
        self.action_frame = make_frame(bar, bg=CARD)
        self.action_frame.pack(side="right", padx=16, pady=8)

        # Sprint indicator
        self.sprint_badge = tk.Label(bar, text="No sprint", font=("Consolas", 9, "bold"),
                                      bg=BG3, fg=MUTED, padx=12, pady=5)
        self.sprint_badge.pack(side="right", padx=12, pady=10)

    def _switch_page(self, name):
        for n, btn in self.nav_btns.items():
            if n == name:
                btn.configure(bg=A1D, fg=TXT, font=("Consolas", 11, "bold"))
            else:
                btn.configure(bg=BG2, fg=MUTED2, font=("Consolas", 11))
        self.pages[name].lift()
        self._current_page = name
        self.page_title.configure(text=name)
        self._update_action_buttons(name)

    def _update_action_buttons(self, name):
        for w in self.action_frame.winfo_children():
            w.destroy()
        actions = {
            "Dashboard": [("+ New Sprint", self._add_sprint)],
            "Burndown":  [("+ New Sprint", self._add_sprint),
                          ("Log Day", self._log_day)],
            "Team":      [("+ Add Member", self._add_member)],
            "Backlog":   [("+ Add Item", self._add_backlog)],
            "PSP Logs":  [("+ Log Time", self._add_psp)],
        }
        for label, cmd in actions.get(name, []):
            make_button(self.action_frame, label, cmd, color=BG,
                        bg_color=A1).pack(side="left", padx=4)

    # ── Actions ───────────────────────────────────────────────────────────
    def _add_member(self):  MemberModal(self, self)
    def _add_sprint(self):  SprintModal(self, self)
    def _add_backlog(self): BacklogModal(self, self)
    def _add_psp(self):     PSPModal(self, self)

    def _log_day(self):
        sp = None
        for s in self.data.sprints:
            if s["name"] == self.data.active_sprint:
                sp = s
                break
        if not sp and self.data.sprints:
            sp = self.data.sprints[-1]
        if not sp:
            messagebox.showinfo("Info", "Add a sprint first before logging daily progress.")
            return
        LogDayModal(self, self, sp)

    # ── Refresh ───────────────────────────────────────────────────────────
    def refresh_all(self):
        # Update sidebar footer
        sp = self.data.active_sprint or (
            self.data.sprints[-1]["name"] if self.data.sprints else "")
        if sp:
            self.status_label.configure(text=f"● {sp}", fg=SUCCESS)
            self.sprint_badge.configure(text=f"● {sp}  ACTIVE", fg=SUCCESS, bg=A2D)
        else:
            self.status_label.configure(text="○ No active sprint", fg=MUTED)
            self.sprint_badge.configure(text="No sprint", fg=MUTED, bg=BG3)

        self.team_label.configure(
            text=f"{len(self.data.members)} members · {len(self.data.backlog)} items")

        # Refresh all pages
        for page in self.pages.values():
            page.refresh()


# ─── Entry Point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = SprintLensApp()
    app.mainloop()