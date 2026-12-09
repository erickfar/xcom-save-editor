"""Visual theme for the editor (dark XCOM-inspired palette)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# Palette
BG = "#0e1316"
SURFACE = "#151c21"
SURFACE_2 = "#1c252c"
SURFACE_3 = "#243038"
BORDER = "#2b3a43"
FG = "#e8f0f4"
MUTED = "#8ba0ad"
FAINT = "#5f7481"
ACCENT = "#5bd6a4"
ACCENT_DARK = "#2f7f63"
AMBER = "#f0b45a"
DANGER = "#e57373"
INFO = "#6fb7e8"
SELECT = "#223c34"

FONT = "Segoe UI"
MONO = "Consolas"


def font(size=10, weight="normal"):
    return (FONT, size, weight)


def mono(size=9):
    return (MONO, size)


def apply_theme(root: tk.Tk):
    root.configure(bg=BG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=font(10), background=BG, foreground=FG)
    style.configure("TFrame", background=BG)
    style.configure("Surface.TFrame", background=SURFACE)
    style.configure("Surface2.TFrame", background=SURFACE_2)
    style.configure("Header.TFrame", background=SURFACE)
    style.configure("Card.TFrame", background=SURFACE_2, relief="flat")

    style.configure("TLabel", background=BG, foreground=FG, font=font(10))
    style.configure("Surface.TLabel", background=SURFACE, foreground=FG)
    style.configure("Card.TLabel", background=SURFACE_2, foreground=FG)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=font(9))
    style.configure("CardMuted.TLabel", background=SURFACE_2, foreground=MUTED, font=font(9))
    style.configure("Title.TLabel", background=SURFACE, foreground=FG, font=font(20, "bold"))
    style.configure("Subtitle.TLabel", background=SURFACE, foreground=MUTED, font=font(10))
    style.configure("Section.TLabel", background=BG, foreground=ACCENT, font=font(9, "bold"))
    style.configure("CardValue.TLabel", background=SURFACE_2, foreground=FG, font=font(20, "bold"))
    style.configure("CardCaption.TLabel", background=SURFACE_2, foreground=MUTED, font=font(9))
    style.configure("Danger.TLabel", background=BG, foreground=DANGER, font=font(9))
    style.configure("Amber.TLabel", background=BG, foreground=AMBER, font=font(9))
    style.configure("Accent.TLabel", background=BG, foreground=ACCENT, font=font(9, "bold"))

    style.configure(
        "TButton", background=SURFACE_2, foreground=FG, borderwidth=0,
        focusthickness=0, padding=(12, 7), font=font(9),
    )
    style.map(
        "TButton",
        background=[("pressed", SURFACE_3), ("active", SURFACE_3), ("disabled", SURFACE)],
        foreground=[("disabled", FAINT)],
    )
    style.configure(
        "Accent.TButton", background=ACCENT, foreground="#08221a",
        borderwidth=0, padding=(14, 8), font=font(9, "bold"),
    )
    style.map(
        "Accent.TButton",
        background=[("pressed", "#47b98b"), ("active", "#6fe3b3"),
                    ("disabled", "#243a33")],
        foreground=[("disabled", "#6f8f84")],
    )
    style.configure(
        "Ghost.TButton", background=SURFACE, foreground=MUTED,
        borderwidth=0, padding=(10, 6), font=font(9),
    )
    style.map("Ghost.TButton", background=[("active", SURFACE_2)], foreground=[("active", FG)])
    style.configure(
        "Danger.TButton", background=DANGER, foreground="#2a0b0b",
        borderwidth=0, padding=(12, 7), font=font(9, "bold"),
    )
    style.map("Danger.TButton", background=[("active", "#ef8a8a")])

    style.configure("TEntry", fieldbackground=SURFACE_2, foreground=FG,
                    insertcolor=FG, borderwidth=0, padding=6)
    style.map("TEntry", fieldbackground=[("disabled", SURFACE)])
    style.configure("TCombobox", fieldbackground=SURFACE_2, background=SURFACE_2,
                    foreground=FG, arrowcolor=MUTED, borderwidth=0, padding=5)
    style.map("TCombobox",
              fieldbackground=[("readonly", SURFACE_2), ("disabled", SURFACE)],
              foreground=[("readonly", FG), ("disabled", FAINT)])
    style.configure("TSpinbox", fieldbackground=SURFACE_2, foreground=FG,
                    arrowcolor=MUTED, borderwidth=0, padding=5)

    style.configure("TCheckbutton", background=SURFACE_2, foreground=FG, font=font(9))
    style.map("TCheckbutton", background=[("active", SURFACE_2)])

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 6, 0, 0))
    style.configure("TNotebook.Tab", background=BG, foreground=MUTED,
                    padding=(18, 9), borderwidth=0, font=font(9, "bold"))
    style.map("TNotebook.Tab",
              background=[("selected", SURFACE), ("active", SURFACE_2)],
              foreground=[("selected", ACCENT), ("active", FG)])

    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE,
                    foreground=FG, borderwidth=0, rowheight=30, font=font(9))
    style.configure("Treeview.Heading", background=SURFACE_2, foreground=MUTED,
                    borderwidth=0, relief="flat", font=font(9, "bold"), padding=(6, 6))
    style.map("Treeview",
              background=[("selected", SELECT)],
              foreground=[("selected", FG)])
    style.map("Treeview.Heading", background=[("active", SURFACE_3)])

    style.configure("TPanedwindow", background=BG)
    style.configure("Sash", sashthickness=2, gripcount=0, background=BORDER)
    style.configure("Vertical.TScrollbar", background=SURFACE_2, troughcolor=BG,
                    borderwidth=0, arrowcolor=MUTED, width=12)
    style.configure("Horizontal.TScrollbar", background=SURFACE_2, troughcolor=BG,
                    borderwidth=0, arrowcolor=MUTED)
    style.configure("Vertical.TScrollbar", gripcount=0)
    style.map("Vertical.TScrollbar", background=[("active", SURFACE_3)])

    style.configure("TLabelframe", background=BG, borderwidth=0)
    style.configure("TLabelframe.Label", background=BG, foreground=ACCENT, font=font(9, "bold"))
    style.configure("TProgressbar", background=ACCENT, troughcolor=SURFACE_2,
                    borderwidth=0, thickness=4)
    return style


def card(parent, **kwargs):
    frame = tk.Frame(parent, bg=SURFACE_2, bd=0, highlightthickness=1,
                     highlightbackground=BORDER, **kwargs)
    return frame


def make_logo(parent, size=44):
    canvas = tk.Canvas(parent, width=size, height=size, bg=SURFACE,
                       highlightthickness=0, bd=0)
    pad = 3
    canvas.create_oval(pad, pad, size - pad, size - pad, outline=ACCENT,
                       width=2, fill=SURFACE_2)
    canvas.create_line(12, 12, size - 12, size - 12, fill=ACCENT, width=2)
    canvas.create_line(size - 12, 12, 12, size - 12, fill=ACCENT, width=2)
    return canvas
