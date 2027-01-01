"""TaskCoder - Lightweight desktop Python task generator & interactive runner."""

from __future__ import annotations

import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from ai_engine import fix_code, generate_code
from config import PROVIDERS, has_api_key, load_config, save_config
from offline_templates import match_offline_template
from runner import InteractiveRunner

# Modern dark palette
BG_MAIN = "#12151C"
BG_PANEL = "#1A1F2B"
BG_EDITOR = "#0F1218"
BG_INPUT = "#222938"
BG_BUTTON = "#2B3447"
BG_BUTTON_HOVER = "#364159"
ACCENT = "#4F8CFF"
ACCENT_HOVER = "#669DFF"
SUCCESS = "#2ECC71"
SUCCESS_DARK = "#1E8449"
DANGER = "#E74C3C"
WARNING = "#F39C12"
TEXT_PRIMARY = "#EDF1F7"
TEXT_MUTED = "#98A4B8"
BORDER = "#2A3244"

UI_FONT = ("Segoe UI", 10)
UI_FONT_BOLD = ("Segoe UI", 10, "bold")
TITLE_FONT = ("Segoe UI", 14, "bold")
SMALL_FONT = ("Segoe UI", 9)
CODE_FONT = ("Consolas", 11)

QUICK_TASKS = [
    ("جمع وضرب رقمين", "اكتب برنامج يطلب رقمين ويطبع مجموعهم وحاصل ضربهم"),
    ("زوجي / فردي", "برنامج يطلب رقم ويقول زوجي ولا فردي"),
    ("آلة حاسبة", "اعمل آلة حاسبة بسيطة تطلب رقمين وعملية حسابية"),
    ("جدول الضرب", "اكتب برنامج يطبع جدول الضرب لرقم يدخله اليوزر"),
    ("Factorial", "برنامج يحسب مضروب رقم factorial"),
    ("متوسط وتقدير", "برنامج ياخد درجات طالب ويحسب المتوسط والتقدير"),
]


class SettingsDialog(tk.Toplevel):
    """Modal dialog for configuring the AI provider and API key."""

    def __init__(self, parent: tk.Tk, cfg: dict, on_saved) -> None:
        super().__init__(parent)
        self.title("إعدادات الذكاء الاصطناعي - TaskCoder")
        self.configure(bg=BG_PANEL)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._cfg = dict(cfg)
        self._on_saved = on_saved
        self._show_key = tk.BooleanVar(value=False)

        self._provider_keys = list(PROVIDERS.keys())
        self._provider_labels = [PROVIDERS[k]["label"] for k in self._provider_keys]

        current_provider = self._cfg.get("provider", "gemini")
        self._provider_var = tk.StringVar(
            value=PROVIDERS.get(current_provider, PROVIDERS["gemini"])["label"]
        )
        self._api_key_var = tk.StringVar(value=str(self._cfg.get("api_key", "")))
        self._model_var = tk.StringVar(value=str(self._cfg.get("model", "")))
        self._base_url_var = tk.StringVar(value=str(self._cfg.get("base_url", "")))

        self._build_ui()
        self._center_over(parent)

    def _center_over(self, parent: tk.Tk) -> None:
        self.update_idletasks()
        px = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        py = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(px, 40)}+{max(py, 40)}")

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_PANEL, padx=20, pady=16)
        pad.pack(fill="both", expand=True)

        tk.Label(
            pad,
            text="ربط الذكاء الاصطناعي (عشان يحل أي تاسك)",
            bg=BG_PANEL,
            fg=TEXT_PRIMARY,
            font=UI_FONT_BOLD,
        ).pack(anchor="e", pady=(0, 6))

        tk.Label(
            pad,
            text="من غير API Key التول بتشتغل بالوضع الأوفلاين على القوالب الأساسية.\n"
            "عشان تحل أي تاسك، اعمل مفتاح Gemini مجاني من Google AI Studio:",
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            font=SMALL_FONT,
            justify="right",
        ).pack(anchor="e", pady=(0, 6))

        tk.Button(
            pad,
            text="🌐 افتح صفحة مفتاح Gemini المجاني (aistudio.google.com)",
            command=lambda: webbrowser.open("https://aistudio.google.com/apikey"),
            bg=BG_INPUT,
            fg="#79C0FF",
            activebackground=BG_BUTTON_HOVER,
            activeforeground="#FFFFFF",
            relief="flat",
            font=SMALL_FONT,
            padx=10,
            pady=5,
            cursor="hand2",
        ).pack(anchor="e", pady=(0, 12))

        # Provider selector
        tk.Label(pad, text="المزوّد (Provider):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT).pack(
            anchor="e"
        )
        combo = ttk.Combobox(
            pad,
            textvariable=self._provider_var,
            values=self._provider_labels,
            state="readonly",
            width=46,
            font=UI_FONT,
        )
        combo.pack(fill="x", pady=(4, 10))
        combo.bind("<<ComboboxSelected>>", self._on_provider_changed)

        # API Key
        tk.Label(pad, text="مفتاح الـ API (بيتحفظ محلياً بره GitHub):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT).pack(
            anchor="e"
        )
        key_row = tk.Frame(pad, bg=BG_PANEL)
        key_row.pack(fill="x", pady=(4, 10))
        self._key_entry = tk.Entry(
            key_row,
            textvariable=self._api_key_var,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            show="•",
            font=CODE_FONT,
        )
        self._key_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))
        tk.Checkbutton(
            key_row,
            text="إظهار",
            variable=self._show_key,
            command=self._toggle_key,
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            selectcolor=BG_INPUT,
            activebackground=BG_PANEL,
            activeforeground=TEXT_PRIMARY,
            font=SMALL_FONT,
        ).pack(side="right")

        # Model
        tk.Label(pad, text="اسم الموديل (Model):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT).pack(
            anchor="e"
        )
        tk.Entry(
            pad,
            textvariable=self._model_var,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            font=CODE_FONT,
        ).pack(fill="x", pady=(4, 10), ipady=5)

        # Base URL
        tk.Label(pad, text="Base URL (اتركه كما هو غالباً):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT).pack(
            anchor="e"
        )
        tk.Entry(
            pad,
            textvariable=self._base_url_var,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            font=CODE_FONT,
        ).pack(fill="x", pady=(4, 14), ipady=5)

        # Buttons
        btn_row = tk.Frame(pad, bg=BG_PANEL)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text="حفظ الإعدادات",
            command=self._save,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            activeforeground="#FFFFFF",
            relief="flat",
            font=UI_FONT_BOLD,
            padx=18,
            pady=7,
            cursor="hand2",
        ).pack(side="right", padx=(8, 0))
        tk.Button(
            btn_row,
            text="إلغاء",
            command=self.destroy,
            bg=BG_BUTTON,
            fg=TEXT_PRIMARY,
            activebackground=BG_BUTTON_HOVER,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            font=UI_FONT,
            padx=16,
            pady=7,
            cursor="hand2",
        ).pack(side="right")

    def _toggle_key(self) -> None:
        self._key_entry.configure(show="" if self._show_key.get() else "•")

    def _selected_provider_key(self) -> str:
        label = self._provider_var.get()
        for key, info in PROVIDERS.items():
            if info["label"] == label:
                return key
        return "gemini"

    def _on_provider_changed(self, _event=None) -> None:
        key = self._selected_provider_key()
        self._model_var.set(PROVIDERS[key]["default_model"])
        self._base_url_var.set(PROVIDERS[key]["base_url"])

    def _save(self) -> None:
        provider = self._selected_provider_key()
        self._cfg.update(
            {
                "provider": provider,
                "api_key": self._api_key_var.get().strip(),
                "model": self._model_var.get().strip() or PROVIDERS[provider]["default_model"],
                "base_url": self._base_url_var.get().strip() or PROVIDERS[provider]["base_url"],
            }
        )
        save_config(self._cfg)
        self._on_saved(self._cfg)
        self.destroy()


class TaskCoderApp:
    """Main TaskCoder desktop application."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("TaskCoder — مساعد تاسكات البايثون")
        self.root.geometry("1040x720")
        self.root.minsize(820, 560)
        self.root.configure(bg=BG_MAIN)

        self.cfg = load_config()
        self.auto_run_var = tk.BooleanVar(value=False)
        self._is_busy = False
        self._last_error_text = ""

        self.runner = InteractiveRunner(
            on_output=lambda text: self.root.after(0, self._append_output, text, "stdout"),
            on_exit=lambda code: self.root.after(0, self._on_process_exit, code),
        )

        self._configure_ttk()
        self._build_ui()
        self._bind_shortcuts()
        self._refresh_mode_badge()
        self._append_output(
            "Welcome to TaskCoder! (Offline templates ready)\n"
            "Type a task above and click «اعمل الكود», or try a quick example.\n"
            "For ANY custom task, click «⚙ الإعدادات» and add a free Gemini API key.\n\n",
            "info",
        )
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_ttk(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TPanedwindow", background=BG_MAIN)

    def _build_ui(self) -> None:
        # Header
        header = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x")

        left_hdr = tk.Frame(header, bg=BG_PANEL)
        left_hdr.pack(side="left")
        tk.Label(left_hdr, text="TaskCoder", bg=BG_PANEL, fg=TEXT_PRIMARY, font=TITLE_FONT).pack(
            side="left"
        )
        tk.Label(
            left_hdr,
            text="  |  اكتب التاسك ← يكتب الكود ← يشغله قدامك",
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            font=UI_FONT,
        ).pack(side="left")

        right_hdr = tk.Frame(header, bg=BG_PANEL)
        right_hdr.pack(side="right")

        self.mode_badge = tk.Label(
            right_hdr,
            text="",
            bg=BG_INPUT,
            fg=WARNING,
            font=SMALL_FONT,
            padx=10,
            pady=4,
        )
        self.mode_badge.pack(side="left", padx=(0, 8))

        self._make_button(right_hdr, "⚙ الإعدادات", self._open_settings, bg=BG_BUTTON).pack(side="left")

        # Prompt Area
        prompt_card = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        prompt_card.pack(fill="x", padx=12, pady=(12, 8))

        top_prompt_row = tk.Frame(prompt_card, bg=BG_PANEL)
        top_prompt_row.pack(fill="x", pady=(0, 6))
        tk.Label(
            top_prompt_row,
            text="اكتب المطلوب في التاسك (عربي أو إنجليزي):",
            bg=BG_PANEL,
            fg=TEXT_PRIMARY,
            font=UI_FONT_BOLD,
        ).pack(side="right")
        tk.Label(
            top_prompt_row,
            text="Ctrl+Enter لتوليد الكود  •  F5 للتشغيل",
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            font=SMALL_FONT,
        ).pack(side="left")

        self.prompt_text = tk.Text(
            prompt_card,
            height=3,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            wrap="word",
            font=UI_FONT,
            padx=10,
            pady=8,
        )
        self.prompt_text.pack(fill="x")

        # Quick task chips + Generate button
        action_row = tk.Frame(prompt_card, bg=BG_PANEL)
        action_row.pack(fill="x", pady=(8, 0))

        self.generate_btn = self._make_button(
            action_row,
            "✨ اعمل الكود",
            self._on_generate,
            bg=ACCENT,
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=18,
            pady=7,
        )
        self.generate_btn.pack(side="right")

        tk.Checkbutton(
            action_row,
            text="تشغيل تلقائي بعد التوليد",
            variable=self.auto_run_var,
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            selectcolor=BG_INPUT,
            activebackground=BG_PANEL,
            activeforeground=TEXT_PRIMARY,
            font=SMALL_FONT,
        ).pack(side="right", padx=(0, 12))

        chips_frame = tk.Frame(action_row, bg=BG_PANEL)
        chips_frame.pack(side="left", fill="x", expand=True)
        tk.Label(chips_frame, text="أمثلة سريعة:", bg=BG_PANEL, fg=TEXT_MUTED, font=SMALL_FONT).pack(
            side="left", padx=(0, 6)
        )
        for label, example in QUICK_TASKS:
            chip = tk.Button(
                chips_frame,
                text=label,
                command=lambda txt=example: self._use_quick_task(txt),
                bg=BG_INPUT,
                fg=TEXT_PRIMARY,
                activebackground=BG_BUTTON_HOVER,
                activeforeground=TEXT_PRIMARY,
                relief="flat",
                font=SMALL_FONT,
                padx=8,
                pady=3,
                cursor="hand2",
            )
            chip.pack(side="left", padx=2)

        # Split pane: Code Editor | Output Console
        self.paned = tk.PanedWindow(
            self.root,
            orient="horizontal",
            bg=BG_MAIN,
            sashwidth=6,
            sashrelief="flat",
            borderwidth=0,
        )
        self.paned.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Left Pane: Code Editor
        code_panel = tk.Frame(self.paned, bg=BG_PANEL, padx=10, pady=10)
        code_bar = tk.Frame(code_panel, bg=BG_PANEL)
        code_bar.pack(fill="x", pady=(0, 6))

        tk.Label(code_bar, text="الكود (Python):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT_BOLD).pack(
            side="left"
        )

        self.run_btn = self._make_button(
            code_bar, "▶ تشغيل", self._on_run, bg=SUCCESS_DARK, hover_bg=SUCCESS, bold=True, padx=10, pady=4
        )
        self.run_btn.pack(side="right", padx=(4, 0))

        self.stop_btn = self._make_button(
            code_bar, "■ إيقاف", self._on_stop, bg=BG_BUTTON, hover_bg=DANGER, padx=8, pady=4
        )
        self.stop_btn.configure(state="disabled")
        self.stop_btn.pack(side="right", padx=(4, 0))

        self.fix_btn = self._make_button(
            code_bar, "🔧 إصلاح", self._on_fix_error, bg=BG_BUTTON, padx=8, pady=4
        )
        self.fix_btn.configure(state="disabled")
        self.fix_btn.pack(side="right", padx=(4, 0))

        self._make_button(code_bar, "💾 حفظ", self._on_save, bg=BG_BUTTON, padx=8, pady=4).pack(
            side="right", padx=(4, 0)
        )
        self._make_button(code_bar, "📋 نسخ", self._on_copy, bg=BG_BUTTON, padx=8, pady=4).pack(
            side="right", padx=(4, 0)
        )

        self.code_editor = scrolledtext.ScrolledText(
            code_panel,
            bg=BG_EDITOR,
            fg="#E6EDF3",
            insertbackground="#FFFFFF",
            selectbackground="#264F78",
            relief="flat",
            font=CODE_FONT,
            undo=True,
            wrap="none",
            padx=10,
            pady=10,
        )
        self.code_editor.pack(fill="both", expand=True)

        # Right Pane: Output & Interactive Console
        out_panel = tk.Frame(self.paned, bg=BG_PANEL, padx=10, pady=10)
        out_bar = tk.Frame(out_panel, bg=BG_PANEL)
        out_bar.pack(side="top", fill="x", pady=(0, 6))

        tk.Label(out_bar, text="النتيجة (Console):", bg=BG_PANEL, fg=TEXT_PRIMARY, font=UI_FONT_BOLD).pack(
            side="left"
        )
        self.status_label = tk.Label(out_bar, text="جاهز", bg=BG_INPUT, fg=TEXT_MUTED, font=SMALL_FONT, padx=8, pady=2)
        self.status_label.pack(side="left", padx=(8, 0))

        self._make_button(out_bar, "مسح", self._clear_output, bg=BG_BUTTON, padx=8, pady=4).pack(
            side="right"
        )

        # Pack stdin bar at bottom FIRST so it is never clipped on smaller windows
        stdin_row = tk.Frame(out_panel, bg=BG_PANEL)
        stdin_row.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(stdin_row, text="إدخال (input):", bg=BG_PANEL, fg=TEXT_MUTED, font=SMALL_FONT).pack(
            side="left", padx=(0, 6)
        )
        self.stdin_entry = tk.Entry(
            stdin_row,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            font=CODE_FONT,
        )
        self.stdin_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))
        self.stdin_entry.bind("<Return>", self._on_send_input)
        self.send_btn = self._make_button(
            stdin_row, "إرسال ↵", self._on_send_input, bg=BG_BUTTON, padx=10, pady=4
        )
        self.send_btn.pack(side="right")

        self.output_text = scrolledtext.ScrolledText(
            out_panel,
            bg=BG_EDITOR,
            fg="#D8DEE9",
            insertbackground="#FFFFFF",
            relief="flat",
            font=CODE_FONT,
            wrap="word",
            state="disabled",
            padx=10,
            pady=10,
        )
        self.output_text.pack(side="top", fill="both", expand=True)
        self.output_text.tag_configure("stdout", foreground="#E6EDF3")
        self.output_text.tag_configure("user_input", foreground="#7EE787")
        self.output_text.tag_configure("info", foreground="#79C0FF")
        self.output_text.tag_configure("error", foreground="#FF7B72")
        self.output_text.tag_configure("success", foreground="#56D364")
        self.output_text.tag_configure("rtl_info", foreground="#79C0FF", justify="right")
        self.output_text.tag_configure("rtl_error", foreground="#FF7B72", justify="right")
        self.output_text.tag_configure("rtl_success", foreground="#56D364", justify="right")

        self.paned.add(code_panel, minsize=440, stretch="always")
        self.paned.add(out_panel, minsize=380, stretch="always")
        self.root.after(80, self._set_initial_sash)

    def _set_initial_sash(self) -> None:
        try:
            total_w = self.paned.winfo_width()
            if total_w > 600:
                self.paned.sash_place(0, int(total_w * 0.52), 0)
        except tk.TclError:
            pass

    def _make_button(
        self,
        parent: tk.Misc,
        text: str,
        command,
        bg: str = BG_BUTTON,
        hover_bg: str = BG_BUTTON_HOVER,
        bold: bool = False,
        padx: int = 12,
        pady: int = 5,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#FFFFFF",
            activebackground=hover_bg,
            activeforeground="#FFFFFF",
            disabledforeground="#6D7688",
            relief="flat",
            font=UI_FONT_BOLD if bold else SMALL_FONT,
            padx=padx,
            pady=pady,
            cursor="hand2",
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg) if btn["state"] != "disabled" else None)
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg) if btn["state"] != "disabled" else None)
        return btn

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-Return>", lambda _e: self._on_generate())
        self.root.bind("<F5>", lambda _e: self._on_run())
        self.root.bind("<Escape>", lambda _e: self._on_stop() if self.runner.is_running else None)

    def _refresh_mode_badge(self) -> None:
        if has_api_key(self.cfg):
            provider = self.cfg.get("provider", "gemini").upper()
            self.mode_badge.configure(text=f"● AI: {provider}", fg=SUCCESS)
        else:
            self.mode_badge.configure(text="● وضع أوفلاين (قوالب جاهزة)", fg=WARNING)

    def _open_settings(self) -> None:
        SettingsDialog(self.root, self.cfg, self._on_settings_saved)

    def _on_settings_saved(self, new_cfg: dict) -> None:
        self.cfg = new_cfg
        self._refresh_mode_badge()
        self._append_output("[تم حفظ الإعدادات بنجاح]\n", "success")

    def _use_quick_task(self, text: str) -> None:
        self.prompt_text.delete("1.0", "end")
        self.prompt_text.insert("1.0", text)
        self._on_generate()

    def _set_status(self, text: str, color: str = TEXT_MUTED) -> None:
        self.status_label.configure(text=text, fg=color)

    def _append_output(self, text: str, tag: str = "stdout") -> None:
        self.output_text.configure(state="normal")
        self.output_text.insert("end", text, tag)
        self.output_text.see("end")
        self.output_text.configure(state="disabled")
        if tag == "stdout":
            self._last_error_text += text

    def _clear_output(self) -> None:
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.configure(state="disabled")
        self._last_error_text = ""

    def _set_code(self, code: str) -> None:
        self.code_editor.delete("1.0", "end")
        self.code_editor.insert("1.0", code)

    def _on_generate(self) -> None:
        if self._is_busy:
            return
        prompt = self.prompt_text.get("1.0", "end").strip()
        if not prompt:
            messagebox.showinfo("TaskCoder", "اكتب الأول إنت عايز البرنامج يعمل إيه.")
            self.prompt_text.focus_set()
            return

        # Offline fallback if no API key is configured yet
        if not has_api_key(self.cfg):
            match = match_offline_template(prompt)
            if match is not None:
                self._set_code(match.code)
                self._clear_output()
                self._append_output(f"[وضع أوفلاين] تم تجهيز قالب: {match.name}\n", "info")
                self._set_status("جاهز للتشغيل", SUCCESS)
                self.fix_btn.configure(state="disabled")
                if self.auto_run_var.get():
                    self._on_run()
                else:
                    self._append_output("راجع الكود واضغط «▶ تشغيل (F5)» عشان تشوف النتيجة.\n\n", "info")
                return

            self._append_output(
                "\n[Offline Mode] This task is not in the built-in offline templates.\n"
                "To solve ANY task automatically:\n"
                "  1) Click Settings (top right).\n"
                "  2) Open https://aistudio.google.com/apikey and copy a FREE Gemini key.\n"
                "  3) Paste it and click Save.\n",
                "error",
            )
            self._set_status("يحتاج API Key", WARNING)
            if messagebox.askyesno(
                "تفعيل الذكاء الاصطناعي",
                "التاسك ده مش موجود في القوالب الأوفلاين.\n"
                "تحب أفتح لك «الإعدادات» دلوقتي عشان تضيف مفتاح Gemini المجاني؟",
            ):
                self._open_settings()
            return

        # Generate with configured AI provider in a background thread
        self._is_busy = True
        self.generate_btn.configure(state="disabled", text="⏳ جاري كتابة الكود...")
        self._set_status("جاري التوليد...", ACCENT)

        def worker() -> None:
            try:
                code = generate_code(prompt, self.cfg)
                self.root.after(0, self._on_generate_success, code)
            except Exception as exc:
                self.root.after(0, self._on_generate_error, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_generate_success(self, code: str) -> None:
        self._is_busy = False
        self.generate_btn.configure(state="normal", text="✨ اعمل الكود")
        self._set_code(code)
        self._clear_output()
        self._append_output("[تم توليد الكود بالذكاء الاصطناعي]\n", "success")
        self._set_status("جاهز للتشغيل", SUCCESS)
        self.fix_btn.configure(state="disabled")
        if self.auto_run_var.get():
            self._on_run()
        else:
            self._append_output("راجع الكود بسرعة واضغط «▶ تشغيل (F5)» لتنفيذه.\n\n", "info")

    def _on_generate_error(self, message: str) -> None:
        self._is_busy = False
        self.generate_btn.configure(state="normal", text="✨ اعمل الكود")
        self._set_status("فشل التوليد", DANGER)
        self._append_output(f"\n[خطأ في التوليد] {message}\n", "error")

    def _on_run(self) -> None:
        code = self.code_editor.get("1.0", "end").strip()
        if not code:
            messagebox.showinfo("TaskCoder", "مفيش كود في المحرر عشان نشغله.")
            return

        self._clear_output()
        self._last_error_text = ""
        self._set_status("شغال...", ACCENT)
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.fix_btn.configure(state="disabled")
        self._append_output(">>> تشغيل الكود...\n\n", "info")

        try:
            self.runner.start(code)
            self.stdin_entry.focus_set()
        except Exception as exc:
            self._append_output(f"[تعذر التشغيل] {exc}\n", "error")
            self._on_process_exit(1)

    def _on_send_input(self, _event=None) -> None:
        value = self.stdin_entry.get()
        if not self.runner.is_running:
            return
        self.stdin_entry.delete(0, "end")
        self._append_output(value + "\n", "user_input")
        self.runner.send_input(value)

    def _on_stop(self) -> None:
        self.runner.stop()
        self._append_output("\n[تم إيقاف التشغيل]\n", "info")

    def _on_process_exit(self, exit_code: int | None) -> None:
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        if exit_code is None:
            self._set_status("متوقف", WARNING)
        elif exit_code == 0:
            self._append_output("\n[✓ انتهى البرنامج بنجاح]\n", "success")
            self._set_status("انتهى (0)", SUCCESS)
        else:
            self._append_output(f"\n[✗ انتهى بخطأ (code {exit_code})]\n", "error")
            self._set_status(f"خطأ ({exit_code})", DANGER)
            if has_api_key(self.cfg):
                self.fix_btn.configure(state="normal")

    def _on_fix_error(self) -> None:
        if self._is_busy or not has_api_key(self.cfg):
            return
        code = self.code_editor.get("1.0", "end").strip()
        if not code or not self._last_error_text.strip():
            return

        self._is_busy = True
        self.fix_btn.configure(state="disabled")
        self._set_status("جاري إصلاح الخطأ...", ACCENT)
        self._append_output("\n[جاري إرسال الخطأ للـ AI لإصلاح الكود...]\n", "info")

        err = self._last_error_text

        def worker() -> None:
            try:
                fixed = fix_code(code, err, self.cfg)
                self.root.after(0, self._on_generate_success, fixed)
            except Exception as exc:
                self.root.after(0, self._on_generate_error, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_save(self) -> None:
        code = self.code_editor.get("1.0", "end").strip()
        if not code:
            messagebox.showinfo("TaskCoder", "مفيش كود يتحفظ.")
            return
        path = filedialog.asksaveasfilename(
            title="حفظ ملف Python",
            defaultextension=".py",
            filetypes=[("Python Files", "*.py"), ("All Files", "*.*")],
        )
        if path:
            Path(path).write_text(code + "\n", encoding="utf-8")
            self._append_output(f"\n[تم حفظ الملف]: {path}\n", "success")

    def _on_copy(self) -> None:
        code = self.code_editor.get("1.0", "end").strip()
        if not code:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(code)
        self._set_status("تم النسخ ✓", SUCCESS)

    def _on_close(self) -> None:
        self.runner.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    TaskCoderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
