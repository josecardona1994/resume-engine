"""Resume Engine — Desktop GUI (double-click to launch, no console)."""

import os
import sys
import threading
import subprocess
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

# ── Colours ──────────────────────────────────────────────────────────────────
BG_DARK   = "#2c2c2c"
BG_MID    = "#3a3a3a"
BG_LIGHT  = "#f5f5f5"
ACCENT    = "#ffffff"
ACCENT2   = "#bbbbbb"
BTN_GREEN = "#4caf50"
BTN_BLUE  = "#2196f3"
BTN_GREY  = "#555555"
CHAT_USER = "#1a73e8"
CHAT_BOT  = "#333333"
FONT_MAIN = ("Segoe UI", 10)
FONT_HEAD = ("Segoe UI", 11, "bold")
FONT_MONO = ("Consolas", 9)


class ResumeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Resume Engine")
        self.geometry("480x520")
        self.resizable(False, False)
        self.configure(bg=BG_DARK)
        self._set_icon()
        self._build_ui()

    def _set_icon(self):
        try:
            icon_path = BASE_DIR / "icon.ico"
            if icon_path.exists():
                self.iconbitmap(str(icon_path))
        except Exception:
            pass

    def _build_ui(self):
        # ── Header ──
        hdr = tk.Frame(self, bg=BG_DARK, pady=20)
        hdr.pack(fill="x", padx=30)

        tk.Label(hdr, text="Resume Engine", font=("Segoe UI", 18, "bold"),
                 bg=BG_DARK, fg=ACCENT).pack(anchor="w")
        tk.Label(hdr, text="Jose Aristides Cardona", font=("Segoe UI", 9),
                 bg=BG_DARK, fg=ACCENT2).pack(anchor="w")

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=30)

        # ── Main buttons ──
        body = tk.Frame(self, bg=BG_DARK, pady=10)
        body.pack(fill="both", expand=True, padx=30)

        tk.Label(body, text="GENERATE", font=("Segoe UI", 7, "bold"),
                 bg=BG_DARK, fg=ACCENT2).pack(anchor="w", pady=(16, 4))

        btn_row1 = tk.Frame(body, bg=BG_DARK)
        btn_row1.pack(fill="x", pady=2)
        self._btn(btn_row1, "  Generate PDF", BTN_GREEN, self._gen_pdf).pack(side="left", padx=(0,6))
        self._btn(btn_row1, "  Generate DOCX", BTN_BLUE, self._gen_docx).pack(side="left", padx=(0,6))
        self._btn(btn_row1, "  Both", BTN_GREY, self._gen_both).pack(side="left")

        self._btn(body, "  Preview in browser", BTN_GREY, self._preview,
                  full=True).pack(fill="x", pady=(4,0))

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=14)

        tk.Label(body, text="UPDATE WITH AI", font=("Segoe UI", 7, "bold"),
                 bg=BG_DARK, fg=ACCENT2).pack(anchor="w", pady=(0, 4))

        self._btn(body, "  Chat with Claude to update resume",
                  "#9c27b0", self._open_chat, full=True).pack(fill="x")

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=14)

        tk.Label(body, text="LINKEDIN SYNC", font=("Segoe UI", 7, "bold"),
                 bg=BG_DARK, fg=ACCENT2).pack(anchor="w", pady=(0, 4))

        self._btn(body, "  Import LinkedIn Export (.zip)",
                  BTN_GREY, self._sync_linkedin, full=True).pack(fill="x")

        # ── Status bar ──
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Frame(self, bg=BG_MID, height=28)
        status_bar.pack(fill="x", side="bottom")
        tk.Label(status_bar, textvariable=self.status_var,
                 font=("Segoe UI", 8), bg=BG_MID, fg=ACCENT2,
                 anchor="w", padx=12).pack(fill="x", pady=5)

    def _btn(self, parent, text, color, cmd, full=False):
        btn = tk.Button(
            parent, text=text, command=cmd,
            bg=color, fg="white", activebackground=color,
            font=FONT_MAIN, relief="flat", cursor="hand2",
            padx=14, pady=8, bd=0,
        )
        if full:
            btn.configure(anchor="w")
        return btn

    def _set_status(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.status_var.set(f"[{ts}]  {msg}")

    def _run_cmd(self, fmt):
        self._set_status(f"Generating {fmt}...")
        self.update()
        try:
            result = subprocess.run(
                [sys.executable, str(BASE_DIR / "resume.py"), "generate", "--format", fmt],
                capture_output=True, text=True, cwd=str(BASE_DIR)
            )
            if result.returncode == 0:
                self._set_status(f"{fmt.upper()} generated successfully!")
                out_dir = BASE_DIR / "output"
                if fmt in ("pdf", "both"):
                    os.startfile(str(out_dir / "resume.pdf"))
                elif fmt == "docx":
                    os.startfile(str(out_dir / "resume.docx"))
            else:
                self._set_status("Error generating resume.")
                messagebox.showerror("Error", result.stderr or result.stdout)
        except Exception as e:
            self._set_status("Error.")
            messagebox.showerror("Error", str(e))

    def _gen_pdf(self):
        threading.Thread(target=self._run_cmd, args=("pdf",), daemon=True).start()

    def _gen_docx(self):
        threading.Thread(target=self._run_cmd, args=("docx",), daemon=True).start()

    def _gen_both(self):
        threading.Thread(target=self._run_cmd, args=("both",), daemon=True).start()

    def _preview(self):
        threading.Thread(target=lambda: subprocess.run(
            [sys.executable, str(BASE_DIR / "resume.py"), "preview"],
            cwd=str(BASE_DIR)
        ), daemon=True).start()
        self._set_status("Preview opened in browser.")

    def _sync_linkedin(self):
        path = filedialog.askopenfilename(
            title="Select LinkedIn Export ZIP",
            filetypes=[("ZIP files", "*.zip")],
        )
        if not path:
            return
        self._set_status("Syncing LinkedIn data...")
        self.update()
        def run():
            result = subprocess.run(
                [sys.executable, str(BASE_DIR / "resume.py"), "sync-linkedin", path],
                capture_output=True, text=True, cwd=str(BASE_DIR)
            )
            if result.returncode == 0:
                self._set_status("LinkedIn sync complete!")
                threading.Thread(target=self._run_cmd, args=("both",), daemon=True).start()
            else:
                self._set_status("LinkedIn sync error.")
                messagebox.showerror("Error", result.stderr or result.stdout)
        threading.Thread(target=run, daemon=True).start()

    def _open_chat(self):
        ChatWindow(self)


class ChatWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Chat con Claude — Resume Update")
        self.geometry("620x500")
        self.configure(bg=BG_DARK)
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        # ── grid layout: row 0 = header, row 1 = chat (expands), row 2 = regen buttons, row 3 = input
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header ──────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG_DARK, pady=10)
        hdr.grid(row=0, column=0, sticky="ew", padx=0)
        tk.Label(hdr, text="Resume Update — Chat con Claude",
                 font=("Segoe UI", 11, "bold"), bg=BG_DARK, fg=ACCENT,
                 padx=16).pack(anchor="w")
        tk.Label(hdr, text="Describe lo nuevo y yo actualizo tu resume.",
                 font=("Segoe UI", 8), bg=BG_DARK, fg=ACCENT2,
                 padx=16).pack(anchor="w")

        # ── Chat display ─────────────────────────────────────
        self.chat = scrolledtext.ScrolledText(
            self, wrap=tk.WORD, state="disabled",
            font=("Segoe UI", 10), bg="#1e1e1e", fg="#e0e0e0",
            relief="flat", bd=0, padx=14, pady=14,
        )
        self.chat.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.chat.tag_configure("user",  foreground="#64b5f6", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("bot",   foreground="#e0e0e0", font=("Segoe UI", 10))
        self.chat.tag_configure("label", foreground="#555555", font=("Segoe UI", 8, "bold"))
        self.chat.tag_configure("ok",    foreground="#66bb6a", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("dim",   foreground="#777777", font=("Segoe UI", 9, "italic"))

        # ── Regen buttons row (hidden initially) ─────────────
        self.regen_frame = tk.Frame(self, bg=BG_MID)

        # ── Input row ────────────────────────────────────────
        input_row = tk.Frame(self, bg=BG_MID, pady=10)
        input_row.grid(row=3, column=0, sticky="ew")
        input_row.grid_columnconfigure(0, weight=1)

        self.entry = ttk.Entry(input_row, font=("Segoe UI", 11))
        self.entry.grid(row=0, column=0, sticky="ew", padx=(12, 6), ipady=7)
        self.entry.bind("<Return>", lambda e: self._send())

        tk.Button(
            input_row, text="Enviar", command=self._send,
            bg=BTN_BLUE, fg="white", activebackground=BTN_BLUE,
            font=("Segoe UI", 10, "bold"), relief="flat",
            cursor="hand2", padx=18, pady=7, bd=0,
        ).grid(row=0, column=1, padx=(0, 12))

        # ── Initial greeting ─────────────────────────────────
        self._bot(
            "Hola! Cuentame que quieres agregar o cambiar.\n\n"
            "Ejemplos:\n"
            "  - Termine la certificacion AWS Cloud Practitioner\n"
            "  - Construi un proyecto: Resume Engine (github.com/...)\n"
            "  - Agrega la skill: Tableau\n"
            "  - Actualiza mi telefono a 0400000000"
        )

        self.entry.focus_set()

    # ── Print helpers ─────────────────────────────────────────
    def _append(self, text, tag="bot"):
        self.chat.configure(state="normal")
        self.chat.insert("end", text, tag)
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _bot(self, text):
        self._append("\nClaude\n", "label")
        self._append(text + "\n\n", "bot")

    def _user(self, text):
        self._append("\nTu\n", "label")
        self._append(text + "\n\n", "user")

    # ── Send ──────────────────────────────────────────────────
    def _send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.entry.configure(state="disabled")
        self._user(text)
        self._append("Claude esta escribiendo...\n\n", "dim")
        threading.Thread(target=self._call_claude, args=(text,), daemon=True).start()

    def _call_claude(self, user_input: str):
        try:
            from dotenv import load_dotenv
            load_dotenv(BASE_DIR / ".env")
            import yaml
            from anthropic import Anthropic

            profile_path = BASE_DIR / "profile.yaml"
            with open(profile_path, encoding="utf-8") as f:
                profile = yaml.safe_load(f)
            profile_yaml = yaml.dump(profile, allow_unicode=True, sort_keys=False)

            client = Anthropic()
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system="""You are a professional resume writer assistant.
Update the user's profile.yaml based on what they describe.
Rules:
- Use strong action verbs (Developed, Built, Designed, Led, Implemented...)
- Quantify achievements where possible
- Keep bullet points concise, one line each
- For new projects: write a clear 2-3 sentence professional description
- For skills: add appropriate simple-icons slug and hex color (no #)
- Return ONLY valid YAML, no markdown fences, no explanation
- Preserve all existing data; only add or modify what was asked
- Reply in the same language the user writes in""",
                messages=[{
                    "role": "user",
                    "content": (
                        f"Current profile.yaml:\n{profile_yaml}\n\n"
                        f"Update requested: {user_input}\n\n"
                        "Return the complete updated profile.yaml."
                    )
                }]
            )

            updated_yaml_str = response.content[0].text.strip()
            new_profile = yaml.safe_load(updated_yaml_str)

            with open(profile_path, "w", encoding="utf-8") as f:
                yaml.dump(new_profile, f, allow_unicode=True,
                          default_flow_style=False, sort_keys=False)

            self.after(0, self._done)

        except Exception as e:
            self.after(0, lambda err=str(e): self._error(err))

    def _done(self):
        # Remove "escribiendo..." line
        self.chat.configure(state="normal")
        self.chat.delete("end-3l", "end-1c")
        self.chat.configure(state="disabled")

        self._append("\nClaude\n", "label")
        self._append("Perfecto! Resume actualizado.\n", "ok")
        self._append("Quieres que regenere el PDF y DOCX ahora?\n\n", "bot")
        self.entry.configure(state="normal")
        self.entry.focus_set()
        self._show_regen()

    def _error(self, msg: str):
        self.chat.configure(state="normal")
        self.chat.delete("end-3l", "end-1c")
        self.chat.configure(state="disabled")
        self._append("\nError\n", "label")
        self._append(f"{msg}\n\n", "dim")
        self.entry.configure(state="normal")
        self.entry.focus_set()

    def _show_regen(self):
        for w in self.regen_frame.winfo_children():
            w.destroy()
        self.regen_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 4))

        tk.Button(self.regen_frame, text="Si, generar ahora",
                  command=self._regen, bg=BTN_GREEN, fg="white",
                  activebackground=BTN_GREEN, font=FONT_MAIN,
                  relief="flat", cursor="hand2", padx=14, pady=6, bd=0,
                  ).pack(side="left", padx=(0, 8), pady=6)

        tk.Button(self.regen_frame, text="No por ahora",
                  command=lambda: self.regen_frame.grid_remove(),
                  bg=BTN_GREY, fg="white", activebackground=BTN_GREY,
                  font=FONT_MAIN, relief="flat", cursor="hand2",
                  padx=14, pady=6, bd=0,
                  ).pack(side="left", pady=6)

    def _regen(self):
        self.regen_frame.grid_remove()
        self._append("Generando resume...\n\n", "dim")
        def run():
            result = subprocess.run(
                [sys.executable, str(BASE_DIR / "resume.py"),
                 "generate", "--format", "both"],
                capture_output=True, text=True, cwd=str(BASE_DIR)
            )
            if result.returncode == 0:
                self.after(0, lambda: self._append("Listo! PDF abierto.\n\n", "ok"))
                import time; time.sleep(0.3)
                os.startfile(str(BASE_DIR / "output" / "resume.pdf"))
            else:
                self.after(0, lambda: self._error(result.stderr or result.stdout))
        threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    app = ResumeApp()
    app.mainloop()
