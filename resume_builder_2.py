#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║   RESUME FORGE  —  AI-Powered ATS Resume Builder            ║
║   Page 1 : Your Profile   |   Page 2 : JD → LaTeX Resume   ║
║   Violet × Red × Black    |   100% ATS-Optimised Output     ║
╚══════════════════════════════════════════════════════════════╝

Install:
    pip install anthropic PyMuPDF

Run:
    python resume_builder.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import re

try:
    import anthropic
except ImportError:
    raise SystemExit("Please run: pip install anthropic")

try:
    import fitz  # PyMuPDF
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ═══════════════════════════════════════════════════════════════════════════════
#  PALETTE
# ═══════════════════════════════════════════════════════════════════════════════
BG        = "#08080f"
BG2       = "#10101a"
BG3       = "#18182a"
BG4       = "#1e1e30"
VIOLET    = "#8b5cf6"
VIOLET_LT = "#a78bfa"
VIOLET_DK = "#6d28d9"
RED       = "#dc2626"
RED_LT    = "#f87171"
ACCENT    = "#c026d3"
PINK      = "#f472b6"
TEXT      = "#f0eeff"
TEXT_DIM  = "#7c6f9e"
BORDER    = "#2a2040"
SUCCESS   = "#22c55e"
WARN      = "#f59e0b"

FH  = ("Georgia",    22, "bold")
FS  = ("Georgia",    12, "italic")
FL  = ("Consolas",   10, "bold")
FB  = ("Consolas",   10)
FC  = ("Courier New",10)
FBN = ("Georgia",    11, "bold")
FT  = ("Georgia",    28, "bold")

# ═══════════════════════════════════════════════════════════════════════════════
#  ATS SYSTEM PROMPT
# ═══════════════════════════════════════════════════════════════════════════════
ATS_SYSTEM = """You are a world-class ATS resume optimization expert and LaTeX typesetter.

Given a candidate profile AND a job description, produce a 100% ATS-optimised, compilable LaTeX resume that passes ALL modern ATS scanners (Workday, Greenhouse, Taleo, Lever, iCIMS, BambooHR).

=== ATS RULES (NON-NEGOTIABLE) ===
1. Use ONLY standard packages: geometry, hyperref, enumitem, titlesec, xcolor, fontenc, inputenc, lmodern, parskip
2. NO moderncv, NO FontAwesome, NO TikZ — ATS parsers choke on these
3. CLEAN single-column layout only — two-column layouts break ATS parsers
4. Section headers must be plain text (no icons, no special chars in headers)
5. MIRROR keywords from the JD VERBATIM — ATS scans for exact keyword matches
6. Standard section names: Summary, Experience, Education, Skills, Projects, Certifications
7. Dates format: Month YYYY -- Month YYYY (use -- not dash)
8. Bullet points: \\item inside \\begin{itemize} ... \\end{itemize}
9. NO tables, NO columns, NO text boxes
10. Font: lmodern — universally parseable
11. Margins: 0.75in all sides
12. Skills section: comma-separated inline text, NOT bullet points

=== KEYWORD STRATEGY ===
- Extract ALL skills, tools, technologies, methodologies from the JD
- Inject them verbatim into Summary, Experience bullets, Skills section
- Include abbreviations AND full forms (e.g. "Machine Learning (ML)")
- Mirror seniority language from JD exactly

=== OUTPUT ===
- ONLY raw LaTeX — no markdown, no backticks, no explanation
- Start with \\documentclass, end with \\end{document}
- Escape special chars in user data: & % $ # _ { } ~ ^ \\
- Must compile with: pdflatex resume.tex"""


def build_prompt(profile: dict, jd: str) -> str:
    return f"""=== CANDIDATE PROFILE ===
Full Name      : {profile.get('name','')}
Email          : {profile.get('email','')}
Phone          : {profile.get('phone','')}
Location       : {profile.get('location','')}
LinkedIn       : {profile.get('linkedin','')}
GitHub/Website : {profile.get('github','')}

SUMMARY:
{profile.get('summary','')}

EXPERIENCE:
{profile.get('experience','')}

EDUCATION:
{profile.get('education','')}

SKILLS:
{profile.get('skills','')}

PROJECTS:
{profile.get('projects','')}

CERTIFICATIONS:
{profile.get('certs','')}

LANGUAGES:
{profile.get('languages','')}

=== JOB DESCRIPTION ===
{jd}

=== TASK ===
1. Extract every keyword, skill, tool, methodology from the JD
2. Rewrite resume to maximise ATS keyword match for this role
3. Keep all facts truthful — rephrase to match JD language
4. Tailor Summary to this exact role using JD language
5. Output the complete compilable LaTeX document now."""


# ═══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def btn(parent, text, cmd, bg=VIOLET, fg="white", padx=16, pady=7, font=FL, **kw):
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                  activebackground=RED_LT if bg == RED else VIOLET_LT,
                  activeforeground=BG, relief="flat", bd=0,
                  padx=padx, pady=pady, font=font, cursor="hand2", **kw)
    b.bind("<Enter>", lambda e: b.config(bg=RED_LT if bg == RED else (VIOLET_LT if bg == VIOLET else BG4)))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b


def field_entry(parent, var, show=""):
    e = tk.Entry(parent, textvariable=var, font=FB, bg=BG3, fg=TEXT,
                 insertbackground=VIOLET, relief="flat", bd=0, show=show,
                 highlightthickness=1, highlightbackground=BORDER, highlightcolor=VIOLET)
    e.pack(fill="x", ipady=7, pady=(0, 5))


def field_text(parent, height=5, expand=False):
    wrap = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
    wrap.pack(fill="both", expand=expand, pady=(0, 5))
    t = tk.Text(wrap, height=height, font=FB, bg=BG3, fg=TEXT,
                insertbackground=VIOLET, selectbackground=VIOLET_DK,
                selectforeground="white", relief="flat", bd=0, wrap="word",
                padx=6, pady=5)
    t.pack(fill="both", expand=True)
    return t


def label(parent, text, color=VIOLET_LT, font=FL):
    tk.Label(parent, text=text, font=font, bg=parent["bg"],
             fg=color, anchor="w").pack(fill="x", pady=(9, 1))


class ScrollFrame(tk.Frame):
    def __init__(self, parent, bg=BG2):
        super().__init__(parent, bg=bg)
        c = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        self.inner = tk.Frame(c, bg=bg)
        self.inner.bind("<Configure>",
                        lambda e: c.configure(scrollregion=c.bbox("all")))
        c.create_window((0, 0), window=self.inner, anchor="nw")
        c.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        c.pack(side="left", fill="both", expand=True)
        c.bind_all("<MouseWheel>",
                   lambda e: c.yview_scroll(-1*(e.delta//120), "units"))


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Resume Forge  —  ATS LaTeX Builder")
        self.geometry("1320x860")
        self.minsize(1100, 720)
        self.configure(bg=BG)
        self.client    = None
        self.profile   = {}
        self.latex_out = ""
        self.jd_text   = ""
        self._setup_styles()
        self._build()
        self._pulse()

    def _setup_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TNotebook",     background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=BG3, foreground=TEXT_DIM,
                    font=FL, padding=(14, 8))
        s.map("TNotebook.Tab",
              background=[("selected", BG2)],
              foreground=[("selected", VIOLET_LT)])
        s.configure("Vertical.TScrollbar", background=BG3,
                    troughcolor=BG, arrowcolor=VIOLET, borderwidth=0)

    def _build(self):
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        self.p1 = Page1(self.container, self)
        self.p2 = Page2(self.container, self)
        for p in (self.p1, self.p2):
            p.grid(row=0, column=0, sticky="nsew")
        self.show(self.p1)

    def show(self, page):
        page.tkraise()

    _pc = 0
    _pcols = [VIOLET, ACCENT, RED, PINK, RED, ACCENT]

    def _pulse(self):
        c = self._pcols[self._pc % len(self._pcols)]
        for p in (self.p1, self.p2):
            if hasattr(p, "abar"):
                p.abar.config(bg=c)
        self._pc += 1
        self.after(700, self._pulse)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 1  —  PROFILE INPUT
# ═══════════════════════════════════════════════════════════════════════════════
class Page1(tk.Frame):
    def __init__(self, parent, app: App):
        super().__init__(parent, bg=BG)
        self.app = app
        self.flds = {}
        self._build()

    def _build(self):
        # Accent bar
        self.abar = tk.Frame(self, bg=VIOLET, height=4)
        self.abar.pack(fill="x")

        # ── Header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=38, pady=(14, 0))

        # Step pills
        sf = tk.Frame(hdr, bg=BG)
        sf.pack(fill="x")
        self._pill(sf, "01", "PROFILE", True)
        tk.Label(sf, text="  ─────  ", bg=BG, fg=TEXT_DIM).pack(side="left")
        self._pill(sf, "02", "JD → RESUME", False)

        tk.Label(hdr, text="Resume Forge", font=FT,
                 bg=BG, fg=VIOLET_LT, anchor="w").pack(fill="x", pady=(6, 0))
        tk.Label(hdr, text="Step 1 · Fill in your professional profile — we'll tailor your resume to any job in Step 2",
                 font=FS, bg=BG, fg=RED_LT, anchor="w").pack(fill="x")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=38, pady=(10, 0))

        # ── API key row ───────────────────────────────────────────────────────
        api = tk.Frame(self, bg=BG2, pady=5)
        api.pack(fill="x", padx=38, pady=(8, 0))
        tk.Label(api, text="  🔑  ANTHROPIC API KEY", font=FL,
                 bg=BG2, fg=VIOLET).pack(side="left")
        self.api_var = tk.StringVar(value=os.environ.get("ANTHROPIC_API_KEY", ""))
        tk.Entry(api, textvariable=self.api_var, show="•", font=FB,
                 bg=BG3, fg=TEXT, insertbackground=VIOLET,
                 relief="flat", bd=0, width=46).pack(side="left", padx=6, ipady=5)
        btn(api, "  Connect  ", self._connect,
            padx=10, pady=4, font=FL).pack(side="left")
        self.clbl = tk.Label(api, text="  ● Not connected",
                              font=FL, bg=BG2, fg=RED)
        self.clbl.pack(side="left")

        # ── Tabs ──────────────────────────────────────────────────────────────
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=38, pady=10)

        # TAB 1 — Personal
        t1 = self._tab(nb, "  👤  Personal  ")
        sf1 = ScrollFrame(t1); sf1.pack(fill="both", expand=True)
        p = sf1.inner; p.configure(padx=18, pady=12)

        label(p, "Full Name  *")
        self._ef(p, "name")
        label(p, "Email Address  *")
        self._ef(p, "email")
        label(p, "Phone Number")
        self._ef(p, "phone")
        label(p, "City, Country")
        self._ef(p, "location")
        label(p, "LinkedIn URL")
        self._ef(p, "linkedin")
        label(p, "GitHub / Portfolio URL")
        self._ef(p, "github")
        label(p, "Professional Summary  ← ATS reads this first (3–5 lines)")
        self._at(p, "summary", 5)

        # TAB 2 — Experience
        t2 = self._tab(nb, "  💼  Experience  ")
        sf2 = ScrollFrame(t2); sf2.pack(fill="both", expand=True)
        p2 = sf2.inner; p2.configure(padx=18, pady=12)
        tk.Label(p2, text=(
            "Tip: One role per block. Format:\n"
            "Job Title  |  Company  |  Month YYYY – Month YYYY  |  City\n"
            "• Led / Built / Deployed / Reduced… with measurable impact\n"
            "• Quantify results: 40% faster, $2M saved, 10-engineer team"
        ), font=("Consolas", 9), bg=BG2, fg=TEXT_DIM, justify="left").pack(
            anchor="w", pady=(2, 8))
        self._at(p2, "experience", 22, True)

        # TAB 3 — Education
        t3 = self._tab(nb, "  🎓  Education  ")
        sf3 = ScrollFrame(t3); sf3.pack(fill="both", expand=True)
        p3 = sf3.inner; p3.configure(padx=18, pady=12)
        tk.Label(p3, text="Degree  |  Institution  |  Year  |  GPA (optional)",
                 font=("Consolas", 9), bg=BG2, fg=TEXT_DIM).pack(anchor="w", pady=(2, 8))
        self._at(p3, "education", 8)
        label(p3, "Certifications & Awards")
        self._at(p3, "certs", 6)

        # TAB 4 — Skills & Projects
        t4 = self._tab(nb, "  ⚡  Skills & Projects  ")
        sf4 = ScrollFrame(t4); sf4.pack(fill="both", expand=True)
        p4 = sf4.inner; p4.configure(padx=18, pady=12)
        label(p4, "Technical Skills  (comma-separated — better ATS parsing than bullets)")
        self._at(p4, "skills", 4)
        label(p4, "Languages")
        self._at(p4, "languages", 2)
        label(p4, "Projects  (Name  |  Stack  |  What it does  |  GitHub link)")
        self._at(p4, "projects", 10, True)

        # ── Bottom bar ────────────────────────────────────────────────────────
        bot = tk.Frame(self, bg=BG3, pady=8)
        bot.pack(fill="x", padx=38)
        self.slbl = tk.Label(bot, text="Fill in your profile, then continue to Step 2.",
                              font=FB, bg=BG3, fg=TEXT_DIM, anchor="w")
        self.slbl.pack(side="left", padx=8)
        btn(bot, "Save & Continue to Step 2  →",
            self._next, bg=RED, padx=22, pady=10).pack(side="right", padx=4)

        tk.Frame(self, bg=RED, height=3).pack(fill="x", side="bottom")

    # ── helpers ───────────────────────────────────────────────────────────────
    def _pill(self, p, n, lbl_txt, active):
        bg = VIOLET if active else BG3
        fg = "white" if active else TEXT_DIM
        f = tk.Frame(p, bg=bg, padx=10, pady=4); f.pack(side="left")
        tk.Label(f, text=f"{n}  {lbl_txt}", font=FL, bg=bg, fg=fg).pack()

    def _tab(self, nb, lbl_txt):
        f = tk.Frame(nb, bg=BG2); nb.add(f, text=lbl_txt); return f

    def _ef(self, p, key):
        var = tk.StringVar()
        field_entry(p, var)
        self.flds[key] = var

    def _at(self, p, key, h=5, expand=False):
        t = field_text(p, h, expand)
        self.flds[key] = t

    def _connect(self):
        key = self.api_var.get().strip()
        if not key:
            messagebox.showerror("No Key", "Enter your Anthropic API key."); return
        try:
            self.app.client = anthropic.Anthropic(api_key=key)
            self.clbl.config(text="  ● Connected ✓", fg=SUCCESS)
            self.slbl.config(text="API connected! Fill your profile and continue.")
        except Exception as ex:
            messagebox.showerror("Connection Error", str(ex))

    def _next(self):
        d = {}
        for k, w in self.flds.items():
            d[k] = w.get().strip() if isinstance(w, tk.StringVar) else w.get("1.0", "end").strip()
        if not d.get("name") or not d.get("email"):
            messagebox.showwarning("Required", "Name and Email are required."); return
        self.app.profile = d
        self.app.p2.refresh_badge()
        self.app.show(self.app.p2)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 2  —  JD UPLOAD + GENERATE
# ═══════════════════════════════════════════════════════════════════════════════
class Page2(tk.Frame):
    def __init__(self, parent, app: App):
        super().__init__(parent, bg=BG)
        self.app = app
        self._spinning = False
        self._si = 0
        self._sf = [
            "◐  Analysing job description…",
            "◓  Extracting ATS keywords…",
            "◑  Tailoring your resume…",
            "◒  Generating LaTeX…",
        ]
        self._ph_active = True
        self._build()

    def _build(self):
        # Accent bar
        self.abar = tk.Frame(self, bg=RED, height=4)
        self.abar.pack(fill="x")

        # ── Header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=38, pady=(14, 0))

        sf = tk.Frame(hdr, bg=BG); sf.pack(fill="x")
        self._pill(sf, "01", "PROFILE  ✓", False)
        tk.Label(sf, text="  ─────  ", bg=BG, fg=VIOLET).pack(side="left")
        self._pill(sf, "02", "JD → RESUME", True)

        tk.Label(hdr, text="Resume Forge", font=FT,
                 bg=BG, fg=VIOLET_LT, anchor="w").pack(fill="x", pady=(6, 0))
        tk.Label(hdr, text="Step 2 · Upload the Job Description → get a 100% ATS-optimised LaTeX resume in seconds",
                 font=FS, bg=BG, fg=RED_LT, anchor="w").pack(fill="x")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=38, pady=(10, 0))

        # Profile badge
        self.badge = tk.Label(self, text="", font=FL,
                               bg=BG2, fg=VIOLET_LT, anchor="w", padx=14, pady=6)
        self.badge.pack(fill="x", padx=38, pady=(5, 0))

        # ── Two-column body ───────────────────────────────────────────────────
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=38, pady=8)

        # LEFT — JD Input
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        # JD header row
        jdh = tk.Frame(left, bg=BG); jdh.pack(fill="x", pady=(0, 4))
        tk.Label(jdh, text="JOB DESCRIPTION", font=FL,
                 bg=BG, fg=VIOLET).pack(side="left")
        brow = tk.Frame(jdh, bg=BG); brow.pack(side="right")
        btn(brow, "📄 Upload .txt / .pdf", self._upload,
            bg=BG4, fg=VIOLET_LT, padx=10, pady=3, font=FL).pack(side="left", padx=2)
        btn(brow, "✕ Clear", self._clear,
            bg=BG4, fg=RED_LT, padx=8, pady=3, font=FL).pack(side="left")

        # JD text area
        jd_wrap = tk.Frame(left, bg=BORDER, padx=1, pady=1)
        jd_wrap.pack(fill="both", expand=True)
        self.jd = tk.Text(jd_wrap, font=("Consolas", 10),
                          bg="#0b0b18", fg=TEXT_DIM,
                          insertbackground=VIOLET, selectbackground=VIOLET_DK,
                          selectforeground="white", relief="flat", bd=0,
                          wrap="word", padx=8, pady=6)
        self.jd.pack(fill="both", expand=True)
        self._set_placeholder()
        self.jd.bind("<FocusIn>",  self._fi)
        self.jd.bind("<FocusOut>", self._fo)

        # ATS checklist panel
        ck = tk.Frame(left, bg=BG3, padx=12, pady=8)
        ck.pack(fill="x", pady=(8, 0))
        tk.Label(ck, text="ATS OPTIMISATION APPLIED AUTOMATICALLY",
                 font=FL, bg=BG3, fg=VIOLET).pack(anchor="w", pady=(0, 4))
        for item in [
            ("✔", "Single-column layout — parseable by ALL ATS systems"),
            ("✔", "JD keyword mirroring — exact phrase injection"),
            ("✔", "Standard section names — Experience, Education, Skills…"),
            ("✔", "No tables, no text boxes, no fancy packages"),
            ("✔", "Latin Modern font — 100% text-extractable PDF"),
            ("✔", "Quantified bullets moved to top for relevance"),
            ("✔", "Summary rewritten to match this specific role"),
        ]:
            row = tk.Frame(ck, bg=BG3); row.pack(fill="x")
            tk.Label(row, text=item[0], font=FL, bg=BG3, fg=SUCCESS, width=3).pack(side="left")
            tk.Label(row, text=item[1], font=("Consolas", 9),
                     bg=BG3, fg=TEXT_DIM, anchor="w").pack(side="left", fill="x")

        # RIGHT — LaTeX Output
        right = tk.Frame(body, bg=BG2)
        right.pack(side="right", fill="both", expand=True)

        out_hdr = tk.Frame(right, bg=BG3, pady=6, padx=10)
        out_hdr.pack(fill="x")
        tk.Label(out_hdr, text="LaTeX Output  (ATS-Optimised, Compile-Ready)",
                 font=FL, bg=BG3, fg=VIOLET).pack(side="left")
        brow2 = tk.Frame(out_hdr, bg=BG3); brow2.pack(side="right")
        btn(brow2, "Copy", self._copy, bg=VIOLET,
            padx=10, pady=3, font=FL).pack(side="left", padx=2)
        btn(brow2, "Save .tex", self._save, bg=RED,
            padx=10, pady=3, font=FL).pack(side="left")

        self.slbl2 = tk.Label(right, text="", font=FL, bg=BG2, fg=ACCENT)
        self.slbl2.pack(fill="x", padx=8, pady=(4, 0))

        out_wrap = tk.Frame(right, bg=BORDER, padx=1, pady=1)
        out_wrap.pack(fill="both", expand=True)
        self.out = tk.Text(out_wrap, font=FC,
                           bg="#06060e", fg="#e0d8ff",
                           insertbackground=VIOLET, selectbackground=VIOLET_DK,
                           selectforeground="white", relief="flat", bd=0,
                           wrap="none", padx=6, pady=5)
        self.out.pack(fill="both", expand=True)
        self.out.tag_configure("cmd",     foreground=PINK)
        self.out.tag_configure("comment", foreground=TEXT_DIM,
                                font=("Courier New", 10, "italic"))
        self.out.tag_configure("opt",     foreground=WARN)
        self.out.tag_configure("brace",   foreground=RED_LT)

        # Compile hint
        hint = tk.Frame(right, bg=BG3, padx=10, pady=6)
        hint.pack(fill="x")
        tk.Label(hint, text="Compile:  pdflatex resume.tex   (requires TeX Live or MiKTeX)",
                 font=("Consolas", 9), bg=BG3, fg=TEXT_DIM).pack(anchor="w")

        # ── Bottom bar ────────────────────────────────────────────────────────
        bot = tk.Frame(self, bg=BG3, pady=8)
        bot.pack(fill="x", padx=38)
        btn(bot, "← Back to Profile",
            lambda: self.app.show(self.app.p1),
            bg=BG4, fg=TEXT_DIM, padx=12, pady=7, font=FL).pack(side="left", padx=4)
        self.stat = tk.Label(bot, text="Paste or upload a Job Description, then click Generate.",
                              font=FB, bg=BG3, fg=TEXT_DIM, anchor="w")
        self.stat.pack(side="left", padx=12)
        self.gbtn = btn(bot, "⚡  GENERATE ATS RESUME",
                         self._generate, bg=RED, padx=22, pady=10)
        self.gbtn.pack(side="right", padx=4)

        tk.Frame(self, bg=VIOLET, height=3).pack(fill="x", side="bottom")

    # ── helpers ───────────────────────────────────────────────────────────────
    def _pill(self, p, n, lbl_txt, active):
        bg = VIOLET if active else BG3
        fg = "white" if active else TEXT_DIM
        f = tk.Frame(p, bg=bg, padx=10, pady=4); f.pack(side="left")
        tk.Label(f, text=f"{n}  {lbl_txt}", font=FL, bg=bg, fg=fg).pack()

    def refresh_badge(self):
        pr = self.app.profile
        self.badge.config(
            text=f"  Profile loaded  ·  {pr.get('name','')}  ·  {pr.get('email','')}  ·  {pr.get('location','')}")

    # ── JD placeholder ────────────────────────────────────────────────────────
    _PLACEHOLDER = (
        "Paste the Job Description here…\n\n"
        "Or click  📄 Upload .txt / .pdf  above.\n\n"
        "What the AI will do:\n"
        "  ✦  Extract every keyword, skill & tool from the JD\n"
        "  ✦  Mirror them verbatim into your resume\n"
        "  ✦  Reorder bullets by relevance to this role\n"
        "  ✦  Rewrite your summary to match the JD tone\n"
        "  ✦  Output clean, ATS-safe, compilable LaTeX"
    )

    def _set_placeholder(self):
        self.jd.config(fg=TEXT_DIM)
        self.jd.delete("1.0", "end")
        self.jd.insert("1.0", self._PLACEHOLDER)
        self._ph_active = True

    def _fi(self, _):
        if self._ph_active:
            self.jd.delete("1.0", "end")
            self.jd.config(fg="#ccc4ff")
            self._ph_active = False

    def _fo(self, _):
        if not self.jd.get("1.0", "end").strip():
            self._set_placeholder()

    def _upload(self):
        path = filedialog.askopenfilename(
            filetypes=[("Text / PDF", "*.txt *.pdf"), ("All", "*.*")])
        if not path:
            return
        try:
            if path.lower().endswith(".pdf"):
                if not PDF_SUPPORT:
                    messagebox.showwarning(
                        "PyMuPDF not installed",
                        "Install: pip install PyMuPDF\n\nOr paste the JD as text.")
                    return
                doc = fitz.open(path)
                text = "\n".join(pg.get_text() for pg in doc)
            else:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            self.jd.config(fg="#ccc4ff")
            self.jd.delete("1.0", "end")
            self.jd.insert("1.0", text)
            self._ph_active = False
            self.stat.config(text=f"✔ Loaded: {os.path.basename(path)}")
        except Exception as ex:
            messagebox.showerror("Load Error", str(ex))

    def _clear(self):
        self._set_placeholder()

    # ── Generation ────────────────────────────────────────────────────────────
    def _generate(self):
        if not self.app.client:
            messagebox.showwarning("Not Connected",
                                   "Go to Step 1 and connect your Anthropic API key."); return
        if not self.app.profile.get("name"):
            messagebox.showwarning("No Profile",
                                   "Go to Step 1 and fill in your profile."); return
        jd = self.jd.get("1.0", "end").strip()
        if not jd or self._ph_active or len(jd) < 40:
            messagebox.showwarning("No JD", "Please paste or upload a Job Description."); return

        self.app.jd_text = jd
        self.gbtn.config(state="disabled", text="Generating…")
        self.out.delete("1.0", "end")
        self.stat.config(text="Analysing JD and forging your ATS-optimised resume…")
        self._start_spin()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            resp = self.app.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=ATS_SYSTEM,
                messages=[{"role": "user",
                           "content": build_prompt(self.app.profile, self.app.jd_text)}]
            )
            latex = resp.content[0].text.strip()
            if latex.startswith("```"):
                lines = latex.split("\n")
                latex = "\n".join(lines[1:])
            if latex.rstrip().endswith("```"):
                latex = "\n".join(latex.split("\n")[:-1])
            latex = latex.strip()
            self.app.latex_out = latex
            self.after(0, self._show, latex)
        except Exception as ex:
            self.after(0, self._err, str(ex))

    def _show(self, latex: str):
        self._stop_spin()
        self.out.delete("1.0", "end")
        self.out.insert("end", latex)
        self._highlight(latex)
        self.gbtn.config(state="normal", text="⚡  GENERATE ATS RESUME")
        lc = latex.count("\n")
        self.stat.config(
            text=f"✔  Done! {lc} lines · {len(latex)} chars · Compile: pdflatex resume.tex")

    def _err(self, msg):
        self._stop_spin()
        self.gbtn.config(state="normal", text="⚡  GENERATE ATS RESUME")
        self.stat.config(text=f"Error: {msg}")
        messagebox.showerror("Generation Failed", msg)

    def _highlight(self, latex: str):
        for i, line in enumerate(self.out.get("1.0", "end").split("\n"), start=1):
            s = line.strip()
            if s.startswith("%"):
                self.out.tag_add("comment", f"{i}.0", f"{i}.end")
            elif s.startswith("\\"):
                end = len(line.split("{")[0]) if "{" in line else len(line)
                self.out.tag_add("cmd", f"{i}.0", f"{i}.{end}")
                for m in re.finditer(r"\[.*?\]", line):
                    self.out.tag_add("opt", f"{i}.{m.start()}", f"{i}.{m.end()}")
            for m in re.finditer(r"[{}]", line):
                self.out.tag_add("brace", f"{i}.{m.start()}", f"{i}.{m.start()+1}")

    def _copy(self):
        if not self.app.latex_out: return
        self.clipboard_clear(); self.clipboard_append(self.app.latex_out)
        self.stat.config(text="✔ Copied to clipboard!")

    def _save(self):
        if not self.app.latex_out:
            messagebox.showinfo("Nothing to save", "Generate a resume first."); return
        name = self.app.profile.get("name", "resume").lower().replace(" ", "_")
        path = filedialog.asksaveasfilename(
            defaultextension=".tex",
            filetypes=[("LaTeX files", "*.tex"), ("All files", "*.*")],
            initialfile=f"{name}_ats_resume.tex")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.app.latex_out)
            self.stat.config(text=f"✔ Saved → {path}")

    # ── Spinner ───────────────────────────────────────────────────────────────
    def _start_spin(self):
        self._spinning = True; self._tick()

    def _stop_spin(self):
        self._spinning = False; self.slbl2.config(text="")

    def _tick(self):
        if not self._spinning: return
        cols = [VIOLET, RED_LT, ACCENT, PINK]
        self.slbl2.config(text=self._sf[self._si % 4],
                           fg=cols[self._si % 4])
        self._si += 1
        self.after(400, self._tick)


# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    App().mainloop()
