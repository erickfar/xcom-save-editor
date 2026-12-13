"""Tkinter GUI for the XCOM Save Editor."""
from __future__ import annotations

import os
import sys
import time
import traceback
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
from typing import Dict, List, Optional

from . import __version__, i18n, saver
from .base_data import read_base
from .game_data import Localization, find_game_dir
from .hangar_data import read_hangar
from .model import (
    Checkpoint, Property, SaveFile, VERSION_ANDROID, VERSION_EU, VERSION_EW,
    prop_by_name, walk_properties,
)
from .parser import ParseError, parse_save
from .paths import SaveInfo, SaveLocation, detect_locations, documents_dir, list_saves
from .sections import (
    CountryRow, ItemRow, SoldierRow, UnitRow, build_summary, countries,
    soldier_power, storage_items, strategy_soldiers, tactical_units,
)
from .dialogs import (
    CountryDialog, DonationDialog, ItemDialog, PropertyDialog, ShipDialog,
    SoldierDialog, ValueDialog,
)
from .theme import (
    ACCENT, ACCENT_DARK, AMBER, BG, BORDER, DANGER, FAINT, FG, INFO, MUTED,
    SELECT, SURFACE, SURFACE_2, SURFACE_3, apply_theme, card, font, make_logo,
    mono,
)

APP_TITLE = "XCOM Save Editor"
APP_SUBTITLE = "Enemy Unknown / Enemy Within · editor de partidas"


def T(text: str, **kwargs) -> str:
    return i18n.tr(text, **kwargs)


def _number(n: int) -> str:
    text = f"{n:,}"
    return text if i18n.LANG == "en" else text.replace(",", ".")


def _human_size(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"


class XcomEditor(tk.Tk):
    def __init__(self, initial_save: Optional[str] = None,
                 initial_tab: Optional[str] = None, demo: bool = False):
        super().__init__()
        self.language = i18n.load_language()
        i18n.set_language(self.language)
        self.initial_save = os.path.abspath(initial_save) if initial_save else None
        self.initial_tab = initial_tab
        self.demo = demo
        self.title(APP_TITLE)
        self.geometry("1320x820")
        self.minsize(1100, 700)
        self.configure(bg=BG)
        try:
            from .util import asset_path
            self.iconbitmap(asset_path("xcom_editor.ico"))
        except Exception:
            pass
        self.style = apply_theme(self)

        self.locations: List[SaveLocation] = []
        self._extra_locations: List[str] = []
        self.location: Optional[SaveLocation] = None
        self.saves: List[SaveInfo] = []
        self.selected_info: Optional[SaveInfo] = None
        self.save: Optional[SaveFile] = None
        self.loc: Optional[Localization] = None
        self.soldiers: List[SoldierRow] = []
        self.units: List[UnitRow] = []
        self.items: List[ItemRow] = []
        self.country_rows: List[CountryRow] = []
        self._tree_objects: Dict[str, object] = {}
        self._tree_loaded: set = set()
        self._loading = False
        self._dirty = False
        self._save_sort_key = "fecha"
        self._save_sort_reverse = True

        self.var_status = tk.StringVar(value="Detectando partidas…")
        self.var_dirty = tk.StringVar(value="Sin cambios")
        self.var_path = tk.StringVar(value="")
        self.var_filter = tk.StringVar(value="")
        self.var_soldier_filter = tk.StringVar(value="")
        self.var_show_unavailable = tk.BooleanVar(value=False)
        self.soldier_view = []
        self.var_unit_filter = tk.StringVar(value="")
        self.var_item_filter = tk.StringVar(value="")
        self.var_data_filter = tk.StringVar(value="")
        self._data_filter_job = None

        self._build_ui()
        self.after(120, self.start)

    # ------------------------------------------------------------------ build
    def _build_ui(self):
        self._build_header()
        self._build_body()
        self._build_footer()
        self.bind("<Control-s>", lambda e: self.save_changes())
        self.bind("<F5>", lambda e: self.reload_saves())
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_header(self):
        header = tk.Frame(self, bg=SURFACE, height=78)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        left = tk.Frame(header, bg=SURFACE)
        left.pack(side="left", padx=(20, 0), pady=12)
        logo = make_logo(left, 48)
        logo.pack(side="left", padx=(0, 12))
        titles = tk.Frame(left, bg=SURFACE)
        titles.pack(side="left")
        tk.Label(titles, text=APP_TITLE, bg=SURFACE, fg=FG,
                 font=font(19, "bold"), anchor="w").pack(anchor="w")
        tk.Label(titles, text=T(APP_SUBTITLE), bg=SURFACE, fg=MUTED,
                 font=font(9), anchor="w").pack(anchor="w")
        right = tk.Frame(header, bg=SURFACE)
        right.pack(side="right", padx=20)
        self.lang_var = tk.StringVar(value=i18n.language_name(self.language))
        lang = ttk.Combobox(right, textvariable=self.lang_var, state="readonly",
                            values=list(i18n.LANGUAGES.values()), width=10)
        lang.pack(side="left", padx=(0, 12))
        lang.bind("<<ComboboxSelected>>", self._on_language_selected)
        ttk.Button(right, text=T("Abrir carpeta"), style="Ghost.TButton",
                   command=self.open_folder).pack(side="left", padx=4)
        ttk.Button(right, text=T("Actualizar"), style="Ghost.TButton",
                   command=self.reload_saves).pack(side="left", padx=4)
        ttk.Button(right, text=T("Apoyar"), style="Ghost.TButton",
                   command=self.show_donation).pack(side="left", padx=(4, 0))
        ttk.Button(right, text=T("Acerca de"), style="Ghost.TButton",
                   command=self.about).pack(side="left", padx=(4, 0))

        pathbar = tk.Frame(self, bg=SURFACE_2, height=42)
        pathbar.pack(fill="x", side="top")
        pathbar.pack_propagate(False)
        tk.Label(pathbar, text=T("PARTIDAS EN"), bg=SURFACE_2, fg=FAINT,
                 font=font(8, "bold")).pack(side="left", padx=(20, 8))
        ttk.Button(pathbar, text=T("Elegir carpeta…"), style="Ghost.TButton",
                   command=self.choose_folder).pack(side="right", padx=(8, 16))
        self.path_combo = ttk.Combobox(pathbar, textvariable=self.var_path,
                                       state="readonly", width=40)
        self.path_combo.pack(side="left", fill="x", expand=True, pady=7)
        self.path_combo.bind("<<ComboboxSelected>>", self._on_path_selected)

    def _build_body(self):
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=(12, 8))
        self.paned = ttk.Panedwindow(body, orient="horizontal")
        self.paned.pack(fill="both", expand=True)
        self._build_sidebar(self.paned)
        self._build_main(self.paned)

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=SURFACE, width=440)
        side.pack_propagate(False)
        parent.add(side, weight=0)

        top = tk.Frame(side, bg=SURFACE)
        top.pack(fill="x", padx=14, pady=(14, 6))
        tk.Label(top, text=T("PARTIDAS"), bg=SURFACE, fg=ACCENT,
                 font=font(9, "bold")).pack(side="left")
        self.lbl_save_count = tk.Label(top, text="0", bg=SURFACE, fg=MUTED,
                                       font=font(9))
        self.lbl_save_count.pack(side="right")
        tk.Label(side, text=T("Clic en una columna para ordenar"),
                 bg=SURFACE, fg=FAINT, font=font(8), anchor="w").pack(
            fill="x", padx=14, pady=(0, 4))

        search = tk.Frame(side, bg=SURFACE)
        search.pack(fill="x", padx=14, pady=(0, 8))
        ttk.Entry(search, textvariable=self.var_filter).pack(fill="x")
        self.var_filter.trace_add("write", lambda *a: self._fill_save_list())

        tree_wrap = tk.Frame(side, bg=SURFACE)
        tree_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self.save_tree = ttk.Treeview(
            tree_wrap, columns=("tipo", "fecha", "desc"), show="tree headings",
            selectmode="browse",
        )
        self.save_tree.heading("#0", text=T("Nº"),
                               command=lambda: self._sort_save_list("slot"))
        self.save_tree.heading("tipo", text=T("Tipo"),
                               command=lambda: self._sort_save_list("tipo"))
        self.save_tree.heading("fecha", text=T("Modificado"),
                               command=lambda: self._sort_save_list("fecha"))
        self.save_tree.heading("desc", text=T("Descripción"),
                               command=lambda: self._sort_save_list("desc"))
        self.save_tree.column("#0", width=38, stretch=False, anchor="center")
        self.save_tree.column("tipo", width=104, stretch=False, anchor="center")
        self.save_tree.column("fecha", width=102, stretch=False)
        self.save_tree.column("desc", width=168, stretch=True)
        self.save_tree.tag_configure("tactical", foreground=AMBER)
        self.save_tree.tag_configure("geo", foreground=ACCENT)
        self.save_tree.tag_configure("error", foreground=DANGER)
        self.save_tree.tag_configure("ironman", background=SURFACE_2)
        sb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.save_tree.yview)
        self.save_tree.configure(yscrollcommand=sb.set)
        self.save_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.save_tree.bind("<<TreeviewSelect>>", self._on_save_selected)

        self.info_card = tk.Frame(side, bg=SURFACE_2, padx=14, pady=12,
                                  highlightthickness=1, highlightbackground=BORDER)
        self.info_card.pack(fill="x", padx=14, pady=(0, 14))
        self.info_title = tk.Label(self.info_card, text=T("Selecciona una partida"),
                                   bg=SURFACE_2, fg=FG, font=font(10, "bold"),
                                   anchor="w", justify="left", wraplength=330)
        self.info_title.pack(fill="x")
        self.info_body = tk.Label(self.info_card, text="", bg=SURFACE_2, fg=MUTED,
                                  font=font(8), anchor="w", justify="left",
                                  wraplength=330)
        self.info_body.pack(fill="x", pady=(4, 0))

    def _build_main(self, parent):
        main = tk.Frame(parent, bg=BG)
        parent.add(main, weight=1)
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill="both", expand=True)

        self.tab_summary = tk.Frame(self.notebook, bg=BG)
        self.tab_soldiers = tk.Frame(self.notebook, bg=BG)
        self.tab_units = tk.Frame(self.notebook, bg=BG)
        self.tab_items = tk.Frame(self.notebook, bg=BG)
        self.tab_countries = tk.Frame(self.notebook, bg=BG)
        self.tab_base = tk.Frame(self.notebook, bg=BG)
        self.tab_hangar = tk.Frame(self.notebook, bg=BG)
        self.tab_data = tk.Frame(self.notebook, bg=BG)
        self.tab_log = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.tab_summary, text=T("Resumen"))
        self.notebook.add(self.tab_soldiers, text=T("Soldados"))
        self.notebook.add(self.tab_units, text=T("Unidades"))
        self.notebook.add(self.tab_items, text=T("Objetos"))
        self.notebook.add(self.tab_countries, text=T("Países"))
        self.notebook.add(self.tab_base, text=T("Base"))
        self.notebook.add(self.tab_hangar, text=T("Hangar"))
        self.notebook.add(self.tab_data, text=T("Avanzado"))
        self.notebook.add(self.tab_log, text=T("Registro"))

        self._build_summary_tab()
        self._build_soldiers_tab()
        self._build_units_tab()
        self._build_items_tab()
        self._build_countries_tab()
        self._build_base_tab()
        self._build_hangar_tab()
        self._build_data_tab()
        self._build_log_tab()

    def _build_footer(self):
        footer = tk.Frame(self, bg=SURFACE, height=54)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer, textvariable=self.var_status, bg=SURFACE, fg=MUTED,
                 font=font(9), anchor="w").pack(side="left", padx=20)
        self.dirty_label = tk.Label(footer, textvariable=self.var_dirty, bg=SURFACE,
                                    fg=AMBER, font=font(8, "bold"))
        self.dirty_label.pack(side="left", padx=8)
        self.btn_save = ttk.Button(footer, text=T("Guardar cambios"),
                                   style="Accent.TButton",
                                   command=self.save_changes, state="disabled")
        self.btn_save.pack(side="right", padx=20, pady=10)
        ttk.Button(footer, text=T("Recargar partida"), style="Ghost.TButton",
                   command=self.reload_current).pack(side="right", padx=(0, 6), pady=10)
        ttk.Button(footer, text=T("Descartar"), style="Ghost.TButton",
                   command=self.discard_changes).pack(side="right", padx=(0, 6), pady=10)

    # ------------------------------------------------------------------ tabs
    def _build_summary_tab(self):
        self.summary_scroll = tk.Frame(self.tab_summary, bg=BG)
        self.summary_scroll.pack(fill="both", expand=True)
        self.summary_inner = tk.Frame(self.summary_scroll, bg=BG)
        self.summary_inner.pack(fill="both", expand=True, padx=18, pady=16)
        self.summary_header = tk.Frame(self.summary_inner, bg=BG)
        self.summary_header.pack(fill="x")
        self.summary_cards = tk.Frame(self.summary_inner, bg=BG)
        self.summary_cards.pack(fill="x", pady=(16, 0))
        self.summary_notes = tk.Frame(self.summary_inner, bg=BG)
        self.summary_notes.pack(fill="x", pady=(18, 0))

    def _build_soldiers_tab(self):
        _bar, self.soldier_count = self._table_toolbar(
            self.tab_soldiers, self.var_soldier_filter, "Buscar soldado…",
            self._refresh_soldiers, self.edit_soldier)
        ttk.Checkbutton(_bar, text=T("Incluir heridos y bajas"),
                        variable=self.var_show_unavailable,
                        command=self._refresh_soldiers).pack(
            side="left", padx=(10, 0))
        self.soldier_tree = self._make_table(
            self.tab_soldiers,
            ("nombre", "rango", "clase", "estado", "pv", "aim", "will", "xp", "bajas", "misiones"),
            (T("Nombre"), T("Rango"), T("Clase"), T("Estado"), T("PV base"),
             T("Puntería"), T("Voluntad"), "XP", T("Bajas"), T("Misiones")),
            (190, 80, 100, 105, 62, 65, 70, 60, 50, 60),
        )
        self.soldier_tree.tag_configure("wounded", foreground=AMBER)
        self.soldier_tree.tag_configure("kia", foreground=DANGER)
        self.soldier_tree.tag_configure("mia", foreground=INFO)
        self.soldier_tree.bind("<Double-1>", lambda e: self.edit_soldier())
        self.soldier_tree.bind("<Return>", lambda e: self.edit_soldier())

    def _build_units_tab(self):
        _bar, self.unit_count = self._table_toolbar(
            self.tab_units, self.var_unit_filter, "Buscar unidad…",
            self._refresh_units, self.edit_unit)
        self.unit_tree = self._make_table(
            self.tab_units,
            ("nombre", "tipo", "bando", "pv", "pvmax", "aim", "will", "rango", "xp", "bajas"),
            (T("Unidad"), T("Tipo"), T("Bando"), T("PV base"), T("PV efectivo"),
             T("Puntería"), T("Voluntad"), T("Rango"), "XP", T("Bajas")),
            (190, 115, 75, 62, 74, 68, 72, 80, 60, 55),
        )
        self.unit_tree.tag_configure("alien", foreground=AMBER)
        self.unit_tree.tag_configure("soldier", foreground=FG)
        self.unit_tree.bind("<Double-1>", lambda e: self.edit_unit())
        self.unit_tree.bind("<Return>", lambda e: self.edit_unit())

    def _build_items_tab(self):
        _bar, self.item_count = self._table_toolbar(
            self.tab_items, self.var_item_filter, "Buscar objeto…",
            self._refresh_items, self.edit_item)
        self.item_tree = self._make_table(
            self.tab_items,
            ("idx", "objeto", "cantidad", "archivo"),
            (T("Nº"), T("Objeto"), T("Cantidad"), T("Total histórico")),
            (55, 420, 100, 130),
        )
        self.item_tree.bind("<Double-1>", lambda e: self.edit_item())
        self.item_tree.bind("<Return>", lambda e: self.edit_item())

    def _build_countries_tab(self):
        _bar, self.country_count = self._table_toolbar(
            self.tab_countries, None, "", self._refresh_countries,
            self.edit_country)
        self.country_tree = self._make_table(
            self.tab_countries,
            ("pais", "financiacion", "panico", "satelite"),
            (T("País"), T("Financiación"), T("Pánico"), T("Satélite")),
            (300, 130, 90, 90),
        )
        self.country_tree.bind("<Double-1>", lambda e: self.edit_country())
        self.country_tree.bind("<Return>", lambda e: self.edit_country())

    def _build_base_tab(self):
        intro = tk.Frame(self.tab_base, bg=BG)
        intro.pack(fill="x", padx=16, pady=(12, 4))
        head = tk.Frame(intro, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text=T("BASE"), bg=BG, fg=ACCENT,
                 font=font(9, "bold"), anchor="w").pack(side="left")
        ttk.Button(head, text=T("¿Qué es esto?"), style="Ghost.TButton",
                   command=self._show_base_help).pack(side="right")
        tk.Label(intro, text=T("Doble clic para alternar el estado o editar "
                               "las horas. Los cambios se guardan con el resto "
                               "de la partida."),
                 bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
                 wraplength=700).pack(fill="x", pady=(2, 4))
        tk.Label(intro, text=T("Solo se muestran proyectos en curso. Los "
                               "proyectos completados o pendientes no aparecen "
                               "para no romper dependencias."),
                 bg=BG, fg=AMBER, font=font(8), anchor="w", justify="left",
                 wraplength=700).pack(fill="x", pady=(0, 8))
        self.base_notebook = ttk.Notebook(self.tab_base)
        self.base_notebook.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        research = tk.Frame(self.base_notebook, bg=BG)
        foundry = tk.Frame(self.base_notebook, bg=BG)
        construction = tk.Frame(self.base_notebook, bg=BG)
        self.base_notebook.add(research, text=T("Investigación"))
        self.base_notebook.add(foundry, text=T("Forja"))
        self.base_notebook.add(construction, text=T("Construcción"))
        self._base_hint(research, T(
            "Solo se muestran las investigaciones en curso. Doble clic para "
            "editar las horas restantes. Si la tabla está vacía, no hay "
            "ninguna investigación activa."))
        self._base_hint(foundry, T(
            "Solo se muestran los proyectos de forja en curso. Doble clic para "
            "editar las horas restantes. Si la tabla está vacía, no hay "
            "ningún proyecto activo."))
        self._base_hint(construction, T(
            "Solo se muestran las construcciones en curso. Doble clic para "
            "editar las horas restantes. Si la tabla está vacía, no hay "
            "ninguna construcción activa."))
        self.research_tree = self._make_table(
            research, ("tech", "estado", "horas"),
            (T("Tecnología"), T("Estado"), T("Horas")), (420, 140, 80))
        self.foundry_tree = self._make_table(
            foundry, ("proyecto", "estado", "horas"),
            (T("Proyecto"), T("Estado"), T("Horas")), (420, 140, 80))
        self.construction_tree = self._make_table(
            construction, ("tipo", "proyecto", "horas", "cantidad"),
            (T("Tipo"), T("Proyecto"), T("Horas"), T("Cantidad")),
            (110, 380, 90, 90))
        self.research_tree.bind("<Double-1>", lambda e: self._edit_research())
        self.foundry_tree.bind("<Double-1>", lambda e: self._edit_foundry())
        self.construction_tree.bind("<Double-1>", lambda e: self._edit_construction())

    @staticmethod
    def _base_hint(parent, text: str):
        tk.Label(parent, text=text, bg=BG, fg=MUTED, font=font(8),
                 anchor="w", justify="left", wraplength=700).pack(
            fill="x", padx=12, pady=(10, 6))

    def _show_base_help(self):
        messagebox.showinfo(T("Cómo funciona Base"), T(
            "Esta pestaña muestra únicamente proyectos en curso; las "
            "tecnologías investigadas, las pendientes y el historial completado "
            "no se listan para no romper dependencias.\n\n"
            "Investigación: proyecto actual y horas restantes.\n\n"
            "Forja: proyectos activos y horas restantes.\n\n"
            "Construcción: instalaciones y objetos en producción.\n\n"
            "Adelantar las horas de un proyecto ya iniciado no inventa "
            "recursos ni salta requisitos; el juego aplica las recompensas y "
            "desbloqueos cuando el proyecto termina. Haz una copia antes de "
            "probar.",
            parent=self))

    def _refresh_base(self):
        if not hasattr(self, "research_tree"):
            return
        for tree in (self.research_tree, self.foundry_tree, self.construction_tree):
            tree.delete(*tree.get_children())
        if self.save is None or self.save.tactical:
            return
        self.base = read_base(self.save, self.loc)
        research = [row for row in self.base.research if row.current]
        for index, row in enumerate(research):
            self.research_tree.insert(
                "", "end", iid=f"research-{index}",
                values=(row.name, T("Investigando"), row.hours))
        foundry = [row for row in self.base.foundry if row.active]
        for index, row in enumerate(foundry):
            self.foundry_tree.insert(
                "", "end", iid=f"foundry-{index}",
                values=(row.name, T("En curso"), row.hours))
        for index, row in enumerate(self.base.construction):
            kind = T("Instalación") if row.kind == "facility" else T("Objeto")
            quantity = row.quantity if row.kind == "item" else ""
            self.construction_tree.insert("", "end", iid=f"construction-{index}",
                                          values=(kind, row.name, row.hours,
                                                  quantity))

    def _edit_research(self):
        selection = self.research_tree.selection()
        if not selection or self.save is None:
            return
        research = [item for item in self.base.research if item.current]
        row = research[int(selection[0].split("-", 1)[1])]
        if row.hours_prop is None:
            self.var_status.set(T("Solo se puede editar la investigación actual."))
            return
        value = ValueDialog.ask_int(self, T("Horas restantes"),
                                    row.name, row.hours, 0, 1_000_000)
        if value is None:
            return
        saver.set_int(self.save, row.hours_prop, value)
        self._after_edit()

    def _edit_foundry(self):
        selection = self.foundry_tree.selection()
        if not selection or self.save is None:
            return
        foundry = [item for item in self.base.foundry if item.active]
        row = foundry[int(selection[0].split("-", 1)[1])]
        if row.hours_prop is None:
            self.var_status.set(T("Solo se editan las horas de proyectos activos."))
            return
        value = ValueDialog.ask_int(self, T("Horas restantes"),
                                    row.name, row.hours, 0, 1_000_000)
        if value is None:
            return
        saver.set_int(self.save, row.hours_prop, value)
        self._after_edit()

    def _edit_construction(self):
        selection = self.construction_tree.selection()
        if not selection or self.save is None:
            return
        row = self.base.construction[int(selection[0].split("-", 1)[1])]
        if row.hours_prop is None:
            return
        value = ValueDialog.ask_int(self, T("Horas restantes"), row.name,
                                    row.hours, 0, 1_000_000)
        if value is None:
            return
        saver.set_int(self.save, row.hours_prop, value)
        self._after_edit()

    def _table_toolbar(self, parent, var, placeholder, refresh, edit_command):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(bar, text=T("FILTRAR"), bg=BG, fg=FAINT, font=font(8, "bold")).pack(side="left")
        if var is not None:
            entry = ttk.Entry(bar, textvariable=var, width=28)
            entry.pack(side="left", padx=(8, 10))
            var.trace_add("write", lambda *a: refresh())
        count = tk.Label(bar, text="", bg=BG, fg=MUTED, font=font(9))
        count.pack(side="left", padx=(6, 0))
        btn = ttk.Button(bar, text=T("Editar seleccionado"), style="TButton",
                         command=edit_command)
        btn.pack(side="right")
        return bar, count

    def _make_table(self, parent, columns, headings, widths):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        tree = ttk.Treeview(wrap, columns=columns, show="headings", selectmode="browse")
        for col, head, width in zip(columns, headings, widths):
            tree.heading(col, text=head, command=lambda c=col: self._sort_tree(tree, c, False))
            tree.column(col, width=width, stretch=col in ("nombre", "objeto", "pais"))
        ysb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        xsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)
        return tree

    def _build_hangar_tab(self):
        intro = tk.Frame(self.tab_hangar, bg=BG)
        intro.pack(fill="x", padx=16, pady=(12, 6))
        tk.Label(intro, text=T("HANGAR"), bg=BG, fg=ACCENT,
                 font=font(9, "bold"), anchor="w").pack(fill="x")
        tk.Label(intro, text=T("Solo se editan las naves y su arma asignada; "
                               "las mejoras globales pertenecen a la forja."),
                 bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
                 wraplength=700).pack(fill="x", pady=(2, 4))
        self.skyranger_label = tk.Label(intro, text="", bg=BG, fg=MUTED,
                                        font=font(8), anchor="w")
        self.skyranger_label.pack(fill="x", pady=(2, 0))
        self.ship_tree = self._make_table(
            self.tab_hangar,
            ("nombre", "tipo", "estado", "pv", "arma", "bajas"),
            (T("Nombre"), T("Tipo"), T("Estado"), T("PV actuales"),
             T("Arma"), T("Bajas")),
            (150, 110, 110, 90, 220, 70))
        self.ship_tree.bind("<Double-1>", lambda e: self._edit_ship())

    def _refresh_hangar(self):
        if not hasattr(self, "ship_tree"):
            return
        self.ship_tree.delete(*self.ship_tree.get_children())
        self.hangar_ships = []
        if self.save is None or self.save.tactical:
            if hasattr(self, "skyranger_label"):
                self.skyranger_label.configure(text="")
            return
        hangar = read_hangar(self.save, self.loc)
        self.hangar_ships = hangar.ships
        for index, ship in enumerate(hangar.ships):
            self.ship_tree.insert(
                "", "end", iid=f"ship-{index}",
                values=(ship.callsign, ship.type_name, ship.status_name,
                        ship.hp, ship.weapon_name, ship.kills))
        if hangar.dropship is not None and hasattr(self, "skyranger_label"):
            d = hangar.dropship
            self.skyranger_label.configure(text=T(
                "Skyranger: {missions} misiones · {upgrades} mejoras · "
                "{capacity} plazas",
                missions=d.missions, upgrades=d.upgrades,
                capacity=d.capacity))
        elif hasattr(self, "skyranger_label"):
            self.skyranger_label.configure(text="")

    def _edit_ship(self):
        selection = self.ship_tree.selection()
        if not selection or self.save is None:
            return
        ship = self.hangar_ships[int(selection[0].split("-", 1)[1])]
        dlg = ShipDialog(self, self.save, ship, self.loc, self._after_edit)
        self.wait_window(dlg)

    def _build_data_tab(self):
        intro = tk.Frame(self.tab_data, bg=BG)
        intro.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(intro, text=T("AVANZADO"), bg=BG, fg=ACCENT,
                 font=font(9, "bold"), anchor="w").pack(fill="x")
        tk.Label(
            intro,
            text=T("Esta pestaña muestra el árbol interno de la partida. Sirve "
                   "para cambiar propiedades que no tienen una vista propia "
                   "(investigación, instalaciones, IA, etc.). Para lo habitual "
                   "usa Resumen, Soldados u Objetos. Doble clic en un valor "
                   "para editarlo."),
            bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
            wraplength=700,
        ).pack(fill="x", pady=(2, 8))
        bar = tk.Frame(self.tab_data, bg=BG)
        bar.pack(fill="x", padx=16, pady=(0, 8))
        tk.Label(bar, text=T("BUSCAR"), bg=BG, fg=FAINT,
                 font=font(8, "bold")).pack(side="left")
        ttk.Entry(bar, textvariable=self.var_data_filter, width=30).pack(
            side="left", padx=(8, 8))
        self.var_data_filter.trace_add("write", lambda *a: self._schedule_data_filter())
        ttk.Button(bar, text=T("Refrescar"), style="Ghost.TButton",
                   command=self._populate_data_tree).pack(side="right")
        ttk.Button(bar, text=T("Contraer todo"), style="Ghost.TButton",
                   command=self._collapse_data).pack(side="right", padx=(0, 6))
        tk.Label(bar, text=T("Doble clic en un valor para editarlo"), bg=BG,
                 fg=MUTED, font=font(8)).pack(side="left")
        wrap = tk.Frame(self.tab_data, bg=BG)
        wrap.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.data_tree = ttk.Treeview(
            wrap, columns=("tipo", "valor", "offset"), show="tree headings",
            selectmode="browse",
        )
        self.data_tree.heading("#0", text=T("Elemento"))
        self.data_tree.heading("tipo", text=T("Tipo"))
        self.data_tree.heading("valor", text=T("Valor"))
        self.data_tree.heading("offset", text=T("Offset"))
        self.data_tree.column("#0", width=360, stretch=True)
        self.data_tree.column("tipo", width=140, stretch=False)
        self.data_tree.column("valor", width=300, stretch=True)
        self.data_tree.column("offset", width=90, stretch=False, anchor="e")
        self.data_tree.tag_configure("chunk", foreground=ACCENT, font=font(9, "bold"))
        self.data_tree.tag_configure("checkpoint", foreground=INFO)
        self.data_tree.tag_configure("struct", foreground=AMBER)
        self.data_tree.tag_configure("value", foreground=FG)
        ysb = ttk.Scrollbar(wrap, orient="vertical", command=self.data_tree.yview)
        self.data_tree.configure(yscrollcommand=ysb.set)
        self.data_tree.pack(side="left", fill="both", expand=True)
        ysb.pack(side="right", fill="y")
        self.data_tree.bind("<<TreeviewOpen>>", self._on_tree_open)
        self.data_tree.bind("<Double-1>", self._on_tree_double)

    def _build_log_tab(self):
        wrap = tk.Frame(self.tab_log, bg=BG)
        wrap.pack(fill="both", expand=True, padx=16, pady=14)
        self.log_text = tk.Text(wrap, bg=SURFACE, fg=MUTED, insertbackground=FG,
                                bd=0, relief="flat", font=mono(9), wrap="word",
                                padx=12, pady=10)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set, state="disabled")
        self.log_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.log_text.tag_configure("error", foreground=DANGER)
        self.log_text.tag_configure("ok", foreground=ACCENT)
        self.log_text.tag_configure("info", foreground=MUTED)

    # ------------------------------------------------------------------ startup
    def start(self):
        self.log(T("Iniciando {app} {version}", app=APP_TITLE, version=__version__), "info")
        self.log(T("Documentos: {path}", path=documents_dir()), "info")
        game = find_game_dir()
        if game:
            self.log(T("Juego detectado: {path}", path=game), "info")
        else:
            self.log(T("No se detectó la instalación del juego; se usarán nombres genéricos."), "info")
        self.reload_locations()

    def reload_locations(self):
        if self.initial_save and os.path.isdir(self.initial_save):
            loc = SaveLocation(self.initial_save, "?", os.path.basename(self.initial_save.rstrip("\\/")))
            self.locations = [loc]
            self.initial_save = None
            labels = [f"{loc.label}  ·  {loc.path}"]
            self.path_combo["values"] = labels
            self.path_combo.current(0)
            self.var_path.set(labels[0])
            self.load_location(loc)
            return
        self.locations = detect_locations(self._extra_locations)
        labels = [f"{loc.label}  ·  {loc.path}" for loc in self.locations]
        self.path_combo["values"] = labels
        if self.locations:
            idx = 0
            if self.location:
                for i, loc in enumerate(self.locations):
                    if os.path.normcase(loc.path) == os.path.normcase(self.location.path):
                        idx = i
                        break
            self.path_combo.current(idx)
            self.var_path.set(labels[idx])
            self.load_location(self.locations[idx], select_path=self.initial_save)
        else:
            self.var_path.set("")
            self.var_status.set(T("No se encontró ninguna carpeta de partidas. Usa «Elegir carpeta…»."))
            self.log(T("No se encontraron carpetas de partidas conocidas."), "error")

    def _on_path_selected(self, _event=None):
        idx = self.path_combo.current()
        if 0 <= idx < len(self.locations):
            self.load_location(self.locations[idx])

    def choose_folder(self):
        initial = self.location.path if self.location else documents_dir()
        path = filedialog.askdirectory(parent=self, title="Selecciona la carpeta SaveData",
                                       initialdir=initial)
        if not path:
            return
        loc = SaveLocation(path, "?", os.path.basename(path.rstrip("\\/")))
        if path not in self._extra_locations:
            self._extra_locations.append(path)
        if not any(os.path.normcase(l.path) == os.path.normcase(path) for l in self.locations):
            self.locations.append(loc)
            labels = [f"{l.label}  ·  {l.path}" for l in self.locations]
            self.path_combo["values"] = labels
            self.path_combo.current(len(self.locations) - 1)
            self.var_path.set(labels[-1])
        self.load_location(loc)

    def load_location(self, loc: SaveLocation, select_path: Optional[str] = None):
        self.location = loc
        self.saves = list_saves(loc.path)
        self._fill_save_list()
        self.lbl_save_count.configure(text=str(len(self.saves)))
        self.var_status.set(T("{n} partidas en {path}", n=len(self.saves), path=loc.path))
        self.log(T("Carpeta cargada: {path} ({n} partidas)",
                   path=loc.path, n=len(self.saves)), "info")
        if self.saves:
            target = None
            if select_path:
                target = next((s for s in self.saves
                               if os.path.normcase(s.path) == os.path.normcase(select_path)), None)
            if target is None and self.selected_info:
                target = next((s for s in self.saves
                               if s.path == self.selected_info.path), None)
            if target is None:
                healthy = [s for s in self.saves if not s.error]
                target = max(healthy, key=lambda s: s.mtime) if healthy else self.saves[0]
            self._select_tree_path(target.path)

    def _fill_save_list(self):
        selected = self.save_tree.selection()
        selected_path = selected[0] if selected else None
        self.save_tree.delete(*self.save_tree.get_children())
        query = self.var_filter.get().strip().lower()
        items = []
        for info in self.saves:
            if query:
                hay = f"{info.name} {info.description} {info.time} {info.kind}".lower()
                if query not in hay:
                    continue
            items.append(info)
        items.sort(key=lambda i: self._save_sort_value(i, self._save_sort_key),
                   reverse=self._save_sort_reverse)
        self._update_save_sort_headings()
        for info in items:
            tags = []
            if info.error:
                tags = ["error"]
            elif info.tactical:
                tags = ["tactical"]
            else:
                tags = ["geo"]
            if info.ironman:
                tags.append("ironman")
            text = str(info.slot or info.name)
            desc = self._short_description(info)
            modified = time.strftime("%d/%m/%y %H:%M", time.localtime(info.mtime))
            self.save_tree.insert("", "end", iid=info.path, text=text,
                                  values=(info.kind, modified, desc), tags=tags)
        if selected_path and self.save_tree.exists(selected_path):
            self.save_tree.selection_set(selected_path)
            self.save_tree.focus(selected_path)

    @staticmethod
    def _save_sort_value(info: SaveInfo, key: str):
        if key == "slot":
            return (info.slot, info.name.lower())
        if key == "tipo":
            return (info.kind_key, info.name.lower())
        if key == "fecha":
            return (info.mtime, info.name.lower())
        if key == "desc":
            return ((info.description or info.name).lower(), info.name.lower())
        return info.mtime

    def _sort_save_list(self, key: str):
        if key == self._save_sort_key:
            self._save_sort_reverse = not self._save_sort_reverse
        else:
            self._save_sort_key = key
            self._save_sort_reverse = key == "fecha"
        self._fill_save_list()

    def _update_save_sort_headings(self):
        labels = {
            "slot": T("Nº"), "tipo": T("Tipo"),
            "fecha": T("Modificado"), "desc": T("Descripción"),
        }
        columns = {"slot": "#0", "tipo": "tipo", "fecha": "fecha",
                   "desc": "desc"}
        for key, column in columns.items():
            arrow = ""
            if key == self._save_sort_key:
                arrow = " ▼" if self._save_sort_reverse else " ▲"
            self.save_tree.heading(column, text=labels[key] + arrow)

    @staticmethod
    def _short_description(info: SaveInfo) -> str:
        import re
        desc = info.description or info.error or info.name
        desc = re.sub(r"^\d{1,2}/\d{1,2}/\d{4}\s*-\s*\d{1,2}:\d{2}\s*-\s*", "", desc)
        desc = re.sub(r"^AUTOGUARDADO:\s*", "AUTO · ", desc, flags=re.I)
        desc = re.sub(r"^Partida\s+\d+\s*-\s*", "", desc, flags=re.I)
        return desc

    def _select_tree_path(self, path: str):
        if not self.save_tree.exists(path):
            return
        self.save_tree.selection_set(path)
        self.save_tree.focus(path)
        self.save_tree.see(path)
        self._on_save_selected()

    def _on_save_selected(self, _event=None):
        selection = self.save_tree.selection()
        if not selection:
            return
        path = selection[0]
        info = next((s for s in self.saves if s.path == path), None)
        if info is None:
            return
        if (self.save is not None and not self._dirty
                and os.path.normcase(self.save.path) == os.path.normcase(info.path)):
            self.selected_info = info
            self._update_info_card(info)
            return
        if self._dirty:
            if not messagebox.askyesno(
                "Cambios sin guardar",
                "Hay cambios sin guardar. ¿Descartarlos y cargar otra partida?",
                parent=self,
            ):
                # Restore previous selection.
                if self.selected_info and self.save_tree.exists(self.selected_info.path):
                    self.save_tree.selection_set(self.selected_info.path)
                return
            self._dirty = False
        self.selected_info = info
        self._update_info_card(info)
        if info.error:
            self.var_status.set(T("No se puede cargar {name}: {error}",
                                  name=info.name, error=info.error))
            return
        self.load_save(info.path)

    def _update_info_card(self, info: SaveInfo):
        self.info_title.configure(text=info.description or info.name)
        bits = [
            T("Slot {slot} · {kind} · {game}", slot=info.slot,
              kind=info.kind, game=info.game),
            f"{info.time}" if info.time else "",
            T("{size} · {map}", size=_human_size(info.size),
              map=info.map_command[:52]) if info.map_command else _human_size(info.size),
        ]
        bits.append(T("Archivo modificado: {date}", date=time.strftime(
            "%d/%m/%Y %H:%M", time.localtime(info.mtime))))
        flags = []
        if info.ironman:
            flags.append(T("Ironman"))
        if info.autosave:
            flags.append(T("Autoguardado"))
        if flags:
            bits.append(" · ".join(flags))
        self.info_body.configure(text="\n".join(b for b in bits if b))

    # ------------------------------------------------------------------ loading
    def load_save(self, path: str):
        self._loading = True
        self.config(cursor="watch")
        self.var_status.set(T("Cargando {name}…", name=os.path.basename(path)))
        self.update_idletasks()
        t0 = time.time()
        try:
            save = parse_save(path)
            loc = Localization(save.header.language, ui_language=self.language)
            self.save = save
            self.loc = loc
            self._dirty = False
            self._update_dirty()
            self._populate_all()
            dt = time.time() - t0
            self.var_status.set(
                T("{name} · {size} · cargado en {seconds:.2f}s",
                  name=os.path.basename(path),
                  size=_human_size(len(save.original)), seconds=dt)
            )
            self.log(
                T("Cargada {name}: {game}, {kind}, {actors} actores, "
                  "{checkpoints} checkpoints.",
                  name=os.path.basename(path), game=save.header.game_label,
                  kind=T("Táctica") if save.tactical else T("Geoscape"),
                  actors=len(save.global_actors),
                  checkpoints=sum(len(c.checkpoints) for c in save.chunks)),
                "ok",
            )
        except Exception as exc:
            self.save = None
            self.var_status.set(T("Error al cargar {name}",
                                  name=os.path.basename(path)))
            self.log(T("Error al cargar {name}: {error}",
                       name=path, error=exc), "error")
            self.log(traceback.format_exc(), "error")
            messagebox.showerror(T("No se pudo cargar la partida"),
                                 f"{os.path.basename(path)}\n\n{exc}", parent=self)
            self._clear_panels()
        finally:
            self._loading = False
            self.config(cursor="")
            self.update_idletasks()

    def _populate_all(self):
        save = self.save
        if save is None:
            self._clear_panels()
            return
        tactical = save.tactical
        self.notebook.tab(self.tab_soldiers, state="hidden" if tactical else "normal")
        self.notebook.tab(self.tab_units, state="normal" if tactical else "hidden")
        self.notebook.tab(self.tab_items, state="hidden" if tactical else "normal")
        self.notebook.tab(self.tab_countries, state="hidden" if tactical else "normal")
        self.notebook.tab(self.tab_base, state="hidden" if tactical else "normal")
        self.notebook.tab(self.tab_hangar, state="hidden" if tactical else "normal")
        if tactical:
            self.notebook.select(self.tab_summary)
        else:
            self.notebook.select(self.tab_summary)
        self._refresh_summary()
        self.soldiers = strategy_soldiers(save, self.loc) if not tactical else []
        self.units = tactical_units(save, self.loc) if tactical else []
        self.items = storage_items(save, self.loc) if not tactical else []
        self.country_rows = countries(save, self.loc) if not tactical else []
        self._refresh_soldiers()
        self._refresh_units()
        self._refresh_items()
        self._refresh_countries()
        self._refresh_base()
        self._refresh_hangar()
        self._populate_data_tree()
        if self.initial_tab:
            wanted = self.initial_tab.lower()
            aliases = {"datos": "avanzado", "data": "avanzado",
                       "advanced": "avanzado", "summary": "resumen"}
            wanted = aliases.get(wanted, wanted)
            for tab in (self.tab_summary, self.tab_soldiers, self.tab_units,
                        self.tab_items, self.tab_countries, self.tab_base,
                        self.tab_hangar, self.tab_data, self.tab_log):
                if self.notebook.tab(tab, "text").lower() == wanted:
                    self.notebook.select(tab)
                    break
        if self.demo:
            if not getattr(self, "_demo_done", False):
                self._demo_done = True
                self.after(900, self._demo_dialog)

    def _demo_dialog(self):
        tree = None
        action = None
        if self.save is None:
            return
        if self.notebook.select() == str(self.tab_data):
            roots = self.data_tree.get_children()
            if roots:
                self.data_tree.item(roots[0], open=True)
                self.data_tree.focus(roots[0])
                self._on_tree_open(None)
                kids = self.data_tree.get_children(roots[0])
                if kids:
                    self.data_tree.item(kids[0], open=True)
                    self.data_tree.focus(kids[0])
                    self._on_tree_open(None)
                    props = self.data_tree.get_children(kids[0])
                    if props:
                        self.data_tree.see(props[0])
            return
        if self.save.tactical:
            tree, action = self.unit_tree, self.edit_unit
        elif self.notebook.select() == str(self.tab_items):
            tree, action = self.item_tree, self.edit_item
        elif self.notebook.select() == str(self.tab_countries):
            tree, action = self.country_tree, self.edit_country
        else:
            tree, action = self.soldier_tree, self.edit_soldier
        if tree is None:
            return
        children = tree.get_children()
        if children:
            tree.selection_set(children[0])
            tree.focus(children[0])
            action()

    def _clear_panels(self):
        for child in self.summary_header.winfo_children():
            child.destroy()
        for child in self.summary_cards.winfo_children():
            child.destroy()
        for child in self.summary_notes.winfo_children():
            child.destroy()
        for tree in (self.soldier_tree, self.unit_tree, self.item_tree,
                     self.country_tree, self.research_tree, self.foundry_tree,
                     self.construction_tree, self.ship_tree, self.data_tree):
            tree.delete(*tree.get_children())
        self.btn_save.state(["disabled"])

    # ------------------------------------------------------------------ summary
    def _refresh_summary(self):
        for child in self.summary_header.winfo_children():
            child.destroy()
        for child in self.summary_cards.winfo_children():
            child.destroy()
        for child in self.summary_notes.winfo_children():
            child.destroy()
        if self.save is None:
            return
        save = self.save
        hdr = save.header
        left = tk.Frame(self.summary_header, bg=BG)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=hdr.save_description.text or os.path.basename(save.path),
                 bg=BG, fg=FG, font=font(17, "bold"), anchor="w",
                 justify="left", wraplength=720).pack(anchor="w")
        meta = (
            f"{hdr.game_label}  ·  "
            f"{T('Partida táctica (en misión)') if save.tactical else T('Geoscape')}"
            f"  ·  {hdr.time.text or ''}"
        )
        tk.Label(left, text=meta, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").pack(anchor="w", pady=(4, 0))
        if hdr.map_command:
            tk.Label(left, text=hdr.map_command, bg=BG, fg=FAINT, font=mono(8),
                     anchor="w", wraplength=720, justify="left").pack(anchor="w", pady=(2, 0))
        flags = []
        if hdr.ironman:
            flags.append(T("IRONMAN"))
        if hdr.autosave:
            flags.append(T("AUTOGUARDADO"))
        if flags:
            tk.Label(left, text="  ·  ".join(flags), bg=BG, fg=AMBER,
                     font=font(8, "bold"), anchor="w").pack(anchor="w", pady=(6, 0))

        summary = build_summary(save, self.loc)
        if save.tactical:
            cards = [
                (T("Turno"), summary.turn, None, T("Turno actual de la misión")),
                (T("Unidades"), summary.units, None,
                 T("{soldiers} soldados · {aliens} alienígenas",
                   soldiers=summary.tactical_soldiers, aliens=summary.aliens)),
                (T("Soldados"), summary.tactical_soldiers, None,
                 T("Unidades de XCOM en el mapa")),
                (T("Alienígenas"), summary.aliens, None, T("Enemigos presentes")),
            ]
        else:
            cards = [
                (T("Dinero"), _number(summary.cash), "cash", T("Créditos disponibles")),
                (T("Científicos"), summary.scientists, "scientists",
                 T("Personal de laboratorio")),
                (T("Ingenieros"), summary.engineers, "engineers",
                 T("Personal de taller")),
                (T("Soldados"), summary.soldiers_total, None,
                 T("{ready} listos · {wounded} heridos · {kia} KIA",
                   ready=summary.soldiers_ready, wounded=summary.soldiers_wounded,
                   kia=summary.soldiers_kia)),
                (T("Satélites"), summary.satellites, None,
                 T("Países con satélite")),
                (T("Pánico máx."), summary.panic_max, None,
                 T("Media {avg:.1f} / 5", avg=summary.panic_avg)),
            ]
        for i, (title, value, action, hint) in enumerate(cards):
            self._summary_card(self.summary_cards, i, title, value, action, hint)

        notes = []
        if save.tactical:
            notes.append(T(
                "Modo táctico: el editor modifica el primer bloque de la partida y "
                "conserva intacta la sección desconocida que el juego guarda después. "
                "Haz siempre una copia antes de probar cambios en una misión."
            ))
        if save.trailing:
            notes.append(T("Se preservan {size} de datos tácticos no documentados.",
                           size=_human_size(len(save.trailing))))
        notes.append(T(
            "Los cambios se guardan en el archivo original y se crea una copia "
            "de seguridad automática."
        ))
        for note in notes:
            tk.Label(self.summary_notes, text=note, bg=SURFACE_2, fg=MUTED,
                     font=font(9), anchor="w", justify="left", wraplength=680,
                     padx=12, pady=8).pack(fill="x", pady=(0, 6))

    def _summary_card(self, parent, index, title, value, action, hint):
        row, col = divmod(index, 3)
        cardf = card(parent)
        cardf.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0),
                   pady=(0 if row == 0 else 10, 0))
        parent.columnconfigure(col, weight=1)
        inner = tk.Frame(cardf, bg=SURFACE_2, padx=14, pady=12)
        inner.pack(fill="both", expand=True)
        top = tk.Frame(inner, bg=SURFACE_2)
        top.pack(fill="x")
        tk.Label(top, text=title.upper(), bg=SURFACE_2, fg=MUTED,
                 font=font(8, "bold")).pack(side="left")
        if action:
            ttk.Button(top, text=T("Editar"), style="Ghost.TButton",
                       command=lambda a=action: self._edit_summary_value(a)).pack(side="right")
        tk.Label(inner, text=str(value), bg=SURFACE_2, fg=FG,
                 font=font(22, "bold"), anchor="w").pack(anchor="w", pady=(6, 0))
        tk.Label(inner, text=hint, bg=SURFACE_2, fg=MUTED, font=font(8),
                 anchor="w", justify="left", wraplength=260).pack(anchor="w", pady=(4, 0))

    def _edit_summary_value(self, action: str):
        save = self.save
        if save is None:
            return
        try:
            if action == "cash":
                hq = save.find("XComStrategyGame.XGHeadQuarters")
                prop = prop_by_name(hq.properties, "m_iCash") if hq else None
                if prop is None:
                    raise ParseError(T("No se encontró el dinero de la base."))
                value = ValueDialog.ask_int(self, T("Editar dinero"), T("Dinero"),
                                            prop.value, 0, 2_000_000_000)
                if value is not None:
                    saver.set_int(save, prop, value)
                    self._after_edit()
            elif action == "scientists":
                labs = save.find("XComStrategyGame.XGFacility_Labs")
                prop = prop_by_name(labs.properties, "m_iNumScientists") if labs else None
                if prop is None:
                    raise ParseError(T("No se encontraron los científicos."))
                value = ValueDialog.ask_int(self, T("Editar científicos"),
                                            T("Científicos"), prop.value, 0, 100000)
                if value is not None:
                    saver.set_int(save, prop, value)
                    self._after_edit()
            elif action == "engineers":
                eng = save.find("XComStrategyGame.XGFacility_Engineering")
                prop = prop_by_name(eng.properties, "m_iNumEngineers") if eng else None
                if prop is None:
                    raise ParseError(T("No se encontraron los ingenieros."))
                value = ValueDialog.ask_int(self, T("Editar ingenieros"),
                                            T("Ingenieros"), prop.value, 0, 100000)
                if value is not None:
                    saver.set_int(save, prop, value)
                    self._after_edit()
        except Exception as exc:
            messagebox.showerror(T("No se pudo editar"), str(exc), parent=self)

    # ------------------------------------------------------------------ soldiers
    def _refresh_soldiers(self):
        if not hasattr(self, "soldier_tree"):
            return
        self.soldier_tree.delete(*self.soldier_tree.get_children())
        query = self.var_soldier_filter.get().strip().lower()
        show_unavailable = bool(self.var_show_unavailable.get())
        rows = [s for s in self.soldiers
                if show_unavailable or s.status_key == "active"]
        rows.sort(key=soldier_power, reverse=True)
        self.soldier_view = []
        shown = 0
        for s in rows:
            if query and query not in f"{s.full_name} {s.rank_name} {s.class_name} {s.status}".lower():
                continue
            tags = []
            if s.kia:
                tags = ["kia"]
            elif s.mia:
                tags = ["mia"]
            elif s.wounded:
                tags = ["wounded"]
            index = len(self.soldier_view)
            self.soldier_view.append(s)
            self.soldier_tree.insert(
                "", "end", iid=f"soldier-{index}",
                values=(s.full_name, s.rank_name, s.class_name, s.status,
                        s.hp, s.aim, s.will, s.xp, s.kills, s.missions),
                tags=tags,
            )
            shown += 1
        if hasattr(self, "soldier_count"):
            self.soldier_count.configure(text=T("{shown} de {total}",
                                                shown=shown, total=len(self.soldiers)))

    def _selected_soldier(self) -> Optional[SoldierRow]:
        sel = self.soldier_tree.selection()
        if not sel:
            return None
        try:
            idx = int(sel[0].split("-")[1])
            return self.soldier_view[idx]
        except (ValueError, IndexError):
            return None

    def edit_soldier(self):
        row = self._selected_soldier()
        if row is None:
            return
        if self.save is None:
            return
        dlg = SoldierDialog(self, self.save, row, self.loc, self._after_edit)
        self.wait_window(dlg)

    # ------------------------------------------------------------------ units
    def _refresh_units(self):
        if not hasattr(self, "unit_tree"):
            return
        self.unit_tree.delete(*self.unit_tree.get_children())
        query = self.var_unit_filter.get().strip().lower()
        shown = 0
        for i, u in enumerate(self.units):
            if query and query not in f"{u.name} {u.class_name} {u.rank_name}".lower():
                continue
            self.unit_tree.insert(
                "", "end", iid=f"unit-{i}",
                values=(u.name, u.class_name, T("Alien") if u.is_alien else T("XCOM"),
                        u.hp, u.max_hp, u.aim, u.will,
                        u.rank_name, u.soldier.xp if u.soldier else "",
                        u.soldier.kills if u.soldier else ""),
                tags=["alien"] if u.is_alien else ["soldier"],
            )
            shown += 1
        if hasattr(self, "unit_count"):
            self.unit_count.configure(text=T("{shown} de {total}",
                                             shown=shown, total=len(self.units)))

    def _selected_unit(self) -> Optional[UnitRow]:
        sel = self.unit_tree.selection()
        if not sel:
            return None
        try:
            idx = int(sel[0].split("-")[1])
            return self.units[idx]
        except (ValueError, IndexError):
            return None

    def edit_unit(self):
        row = self._selected_unit()
        if row is None or self.save is None:
            return
        dlg = SoldierDialog(self, self.save, row, self.loc, self._after_edit)
        self.wait_window(dlg)

    # ------------------------------------------------------------------ items
    def _refresh_items(self):
        if not hasattr(self, "item_tree"):
            return
        self.item_tree.delete(*self.item_tree.get_children())
        query = self.var_item_filter.get().strip().lower()
        shown = 0
        for i, item in enumerate(self.items):
            if query and query not in item.name.lower():
                continue
            self.item_tree.insert("", "end", iid=f"item-{i}",
                                  values=(item.index, item.name, item.count,
                                          item.archive_count if item.archive_count is not None else ""))
            shown += 1
        if hasattr(self, "item_count"):
            self.item_count.configure(text=T(
                "{shown} objetos · {count} con existencias",
                shown=shown, count=sum(1 for x in self.items if x.count)))

    def _selected_item(self) -> Optional[ItemRow]:
        sel = self.item_tree.selection()
        if not sel:
            return None
        try:
            return self.items[int(sel[0].split("-")[1])]
        except (ValueError, IndexError):
            return None

    def edit_item(self):
        row = self._selected_item()
        if row is None or self.save is None:
            return
        dlg = ItemDialog(self, self.save, row, self._after_edit)
        self.wait_window(dlg)

    # ------------------------------------------------------------------ countries
    def _refresh_countries(self):
        if not hasattr(self, "country_tree"):
            return
        self.country_tree.delete(*self.country_tree.get_children())
        for i, c in enumerate(self.country_rows):
            self.country_tree.insert("", "end", iid=f"country-{i}",
                                     values=(c.name, c.funding, c.panic,
                                             T("Sí") if c.satellite else T("No")))
        if hasattr(self, "country_count"):
            self.country_count.configure(text=T("{n} países", n=len(self.country_rows)))

    def _selected_country(self) -> Optional[CountryRow]:
        sel = self.country_tree.selection()
        if not sel:
            return None
        try:
            return self.country_rows[int(sel[0].split("-")[1])]
        except (ValueError, IndexError):
            return None

    def edit_country(self):
        row = self._selected_country()
        if row is None or self.save is None:
            return
        dlg = CountryDialog(self, self.save, row, self._after_edit)
        self.wait_window(dlg)

    # ------------------------------------------------------------------ data tree
    def _schedule_data_filter(self):
        if self._data_filter_job is not None:
            try:
                self.after_cancel(self._data_filter_job)
            except tk.TclError:
                pass
        self._data_filter_job = self.after(250, self._populate_data_tree)

    @classmethod
    def _props_match(cls, props, query: str, depth: int = 0) -> bool:
        if depth > 8:
            return False
        for prop in props:
            if query in prop.name.lower():
                return True
            if prop.children and cls._props_match(prop.children, query, depth + 1):
                return True
            if prop.kind == "ArrayProperty" and prop.array_kind == "structs":
                for element in prop.elements:
                    if cls._props_match(element, query, depth + 1):
                        return True
        return False

    def _data_matches(self, checkpoint) -> bool:
        query = self.var_data_filter.get().strip().lower()
        if not query:
            return True
        if query in checkpoint.instance_name.lower():
            return True
        if query in checkpoint.class_name.lower():
            return True
        return self._props_match(checkpoint.properties, query)

    def _populate_data_tree(self):
        self._data_filter_job = None
        self.data_tree.delete(*self.data_tree.get_children())
        self._tree_objects.clear()
        self._tree_loaded.clear()
        if self.save is None:
            return
        query = self.var_data_filter.get().strip().lower()
        any_chunk = False
        for ci, chunk in enumerate(self.save.chunks):
            checkpoints = [c for c in chunk.checkpoints if self._data_matches(c)]
            if query and not checkpoints:
                continue
            any_chunk = True
            title = T("Bloque {n} · {game}", n=ci + 1, game=chunk.game_type or "?")
            iid = self.data_tree.insert(
                "", "end", text=title, open=False,
                values=(chunk.class_name,
                        T("{n} checkpoints", n=len(chunk.checkpoints)), ""),
                tags=["chunk"],
            )
            self._tree_objects[iid] = ("chunk", chunk)
        if self.save.trailing and not query:
            iid = self.data_tree.insert(
                "", "end", text=T("Datos tácticos desconocidos (preservados)"),
                values=(T("opaco"), _human_size(len(self.save.trailing)),
                        f"0x{self.save.trailing_offset:x}"),
                tags=["chunk"],
            )
            self._tree_objects[iid] = ("trailing", None)
        if query and not any_chunk:
            self.data_tree.insert("", "end", text=T("Sin resultados"),
                                  values=("", "", ""))

    def _on_tree_open(self, event):
        iid = self.data_tree.focus()
        if not iid or iid in self._tree_loaded:
            return
        obj = self._tree_objects.get(iid)
        if obj is None:
            return
        self._tree_loaded.add(iid)
        kind, value = obj
        if kind == "chunk":
            for chk in value.checkpoints:
                if not self._data_matches(chk):
                    continue
                cid = self.data_tree.insert(
                    iid, "end", text=chk.instance_name,
                    values=(chk.class_name,
                            T("{n} props", n=len(chk.properties)),
                            f"0x{chk.start:x}"),
                    tags=["checkpoint"],
                )
                self._tree_objects[cid] = ("checkpoint", chk)
        elif kind == "checkpoint":
            self._add_property_nodes(iid, value.properties)
        elif kind == "struct":
            self._add_property_nodes(iid, value.children)
        elif kind == "static":
            self._add_property_nodes(iid, value.children)
        elif kind == "array":
            self._add_array_nodes(iid, value)
        elif kind == "struct_array":
            for i, props in enumerate(value):
                sid = self.data_tree.insert(iid, "end", text=f"[{i}]",
                                            values=(T("struct"), "", ""), tags=["struct"])
                self._tree_objects[sid] = ("struct", type("S", (), {"children": props})())

    def _add_property_nodes(self, parent, props):
        for p in props:
            if p.kind == "StaticArrayProperty":
                iid = self.data_tree.insert(
                    parent, "end", text=p.name,
                    values=(T("Array estático"), f"[{len(p.children)}]", ""),
                    tags=["struct"],
                )
                self._tree_objects[iid] = ("static", p)
            elif p.kind == "StructProperty":
                iid = self.data_tree.insert(
                    parent, "end", text=p.name,
                    values=(p.struct_name or T("struct"),
                            T("{n} props", n=len(p.children)), ""),
                    tags=["struct"],
                )
                self._tree_objects[iid] = ("struct", p)
            elif p.kind == "ArrayProperty":
                iid = self.data_tree.insert(
                    parent, "end", text=p.name,
                    values=(T("Array"), f"{T(p.array_kind)} · {p.array_bound}", ""),
                    tags=["struct"],
                )
                self._tree_objects[iid] = ("array", p)
            else:
                text = p.name
                if p.kind == "ByteProperty" and p.enum_type != "None":
                    text = f"{p.name} = {p.enum_value.name if p.enum_value else ''}"
                iid = self.data_tree.insert(
                    parent, "end", text=text,
                    values=(p.kind.replace("Property", ""), self._value_text(p),
                            f"0x{p.start:x}"),
                    tags=["value"],
                )
                self._tree_objects[iid] = ("property", p)

    def _add_array_nodes(self, parent, p: Property):
        if p.array_kind == "structs":
            for i, props in enumerate(p.elements):
                iid = self.data_tree.insert(parent, "end", text=f"[{i}]",
                                            values=(T("struct"), "", ""), tags=["struct"])
                self._tree_objects[iid] = ("struct", type("S", (), {"children": props})())
        elif p.array_kind in ("numbers", "objects"):
            for i, elem in enumerate(p.elements):
                iid = self.data_tree.insert(
                    parent, "end", text=f"[{i}]",
                    values=(T("referencia") if p.array_kind == "objects" else T("int"),
                            elem.value, f"0x{elem.offset:x}"),
                    tags=["value"],
                )
                self._tree_objects[iid] = ("array_element", (p, elem))
        elif p.array_kind == "strings":
            for i, s in enumerate(p.elements):
                self.data_tree.insert(parent, "end", text=f"[{i}]",
                                      values=(T("string"), s.text, f"0x{s.start:x}"))
        elif p.array_kind == "enums":
            for i, e in enumerate(p.elements):
                self.data_tree.insert(parent, "end", text=f"[{i}]",
                                      values=(T("enum"), f"{e.name} · {e.number}", ""))
        else:
            iid = self.data_tree.insert(parent, "end", text=T("datos binarios"),
                                        values=(T("raw"), _human_size(len(p.raw)), ""))
            self._tree_objects[iid] = ("property", p)

    def _value_text(self, p: Property) -> str:
        v = p.display_value
        if isinstance(v, float):
            return f"{v:.4g}"
        return str(v)

    def _on_tree_double(self, event):
        iid = self.data_tree.focus()
        obj = self._tree_objects.get(iid)
        if obj is None:
            return
        kind, value = obj
        if self.save is None:
            return
        if kind == "property":
            p = value
            if p.kind in ("StructProperty", "ArrayProperty", "StaticArrayProperty"):
                return
            dlg = PropertyDialog(self, self.save, p, self._after_edit)
            self.wait_window(dlg)
            if dlg.result:
                try:
                    self.data_tree.set(iid, "valor", self._value_text(p))
                except tk.TclError:
                    pass
        elif kind == "array_element":
            p, elem = value
            dlg = PropertyDialog(self, self.save, p, self._after_edit, array_element=elem)
            self.wait_window(dlg)
            if dlg.result:
                try:
                    self.data_tree.set(iid, "valor", str(elem.value))
                except tk.TclError:
                    pass

    def _collapse_data(self):
        for iid in self.data_tree.get_children():
            self.data_tree.item(iid, open=False)

    # ------------------------------------------------------------------ edits/save
    def _after_edit(self):
        if self.save is None:
            return
        self._dirty = True
        self._update_dirty()
        # Refresh derived views without re-reading the file.
        self._refresh_summary()
        self.soldiers = strategy_soldiers(self.save, self.loc) if not self.save.tactical else []
        self.units = tactical_units(self.save, self.loc) if self.save.tactical else []
        self.items = storage_items(self.save, self.loc) if not self.save.tactical else []
        self.country_rows = countries(self.save, self.loc) if not self.save.tactical else []
        self._refresh_soldiers()
        self._refresh_units()
        self._refresh_items()
        self._refresh_countries()
        self._refresh_base()
        self._refresh_hangar()
        self.var_status.set(T("Cambios sin guardar · pulsa «Guardar cambios» para aplicarlos"))

    def _update_dirty(self):
        self._dirty = bool(self.save and self.save.dirty)
        if self._dirty:
            self.var_dirty.set(T("● CAMBIOS SIN GUARDAR"))
            self.btn_save.state(["!disabled"])
        else:
            self.var_dirty.set(T("Sin cambios"))
            self.btn_save.state(["disabled"])

    def save_changes(self):
        save = self.save
        if save is None or not save.dirty:
            return
        name = os.path.basename(save.path)
        extra = ""
        if save.tactical:
            extra = "\n\n" + T(
                "Partida táctica: se conservará intacta la sección desconocida "
                "del archivo. Prueba el resultado en el juego con una copia."
            )
        if not messagebox.askyesno(
            T("Guardar cambios"),
            T("¿Guardar los cambios en {name}?\n\nSe creará una copia de "
              "seguridad automática.", name=name) + extra,
            parent=self,
        ):
            return
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            target = saver.save_file(save, backup_dir=self._backup_dir())
            self.log(T("Guardado: {path}", path=target), "ok")
            self.log(T("Copia de seguridad: {path}", path=self._backup_dir()), "info")
            path = save.path
            self.load_save(path)
            self._dirty = False
            self._update_dirty()
            self.var_status.set(T("Cambios guardados correctamente"))
            messagebox.showinfo(T("Guardar"), T(
                "La partida se guardó correctamente.\n\nSe creó una copia de "
                "seguridad en la carpeta backups."), parent=self)
        except Exception as exc:
            self.log(T("Error al guardar: {error}", error=exc), "error")
            self.log(traceback.format_exc(), "error")
            messagebox.showerror(T("No se pudo guardar"), str(exc), parent=self)
        finally:
            self.config(cursor="")
            self.update_idletasks()

    def discard_changes(self):
        if not self.save or not self.save.dirty:
            return
        if messagebox.askyesno(T("Descartar"), T("¿Descartar todos los cambios?"), parent=self):
            self.load_save(self.save.path)

    def reload_current(self):
        if self.save is None:
            return
        if self.save.dirty and not messagebox.askyesno(
            T("Recargar"), T("Hay cambios sin guardar. ¿Recargar desde el disco?"),
            parent=self
        ):
            return
        self.load_save(self.save.path)

    def reload_saves(self):
        if self.location:
            self.load_location(self.location)

    def _backup_dir(self):
        from .util import backup_root
        return backup_root()

    def open_folder(self):
        folder = self.location.path if self.location else (self.save.path if self.save else "")
        if not folder:
            return
        folder = folder if os.path.isdir(folder) else os.path.dirname(folder)
        try:
            os.startfile(folder)
        except Exception as exc:
            messagebox.showerror(T("No se pudo abrir la carpeta"), str(exc), parent=self)

    def show_donation(self):
        dlg = DonationDialog(self)
        self.wait_window(dlg)

    def about(self):
        messagebox.showinfo(
            T("Acerca de"),
            f"{APP_TITLE} {__version__}\n\n" + T(
                "Editor de partidas para XCOM: Enemy Unknown / Enemy Within.\n"
                "Basado en la librería xcomsave de tracktwo (GPL-2.0).\n\n"
                "Soporta partidas de geoscape y tácticas (en misión).\n"
                "Los datos del juego se leen de la instalación local; no se incluyen.\n\n"
                "La aplicación es gratuita. Si te resulta útil, puedes apoyar su "
                "desarrollo desde el botón «Apoyar»."
            ),
            parent=self,
        )

    # ------------------------------------------------------------------ language
    def _on_language_selected(self, _event=None):
        label = self.lang_var.get()
        code = next((k for k, v in i18n.LANGUAGES.items() if v == label), self.language)
        if code == self.language:
            return
        if self._dirty:
            if not messagebox.askyesno(
                T("Cambios sin guardar"),
                T("Hay cambios sin guardar. ¿Descartarlos para cambiar de idioma?"),
                parent=self,
            ):
                self.lang_var.set(i18n.language_name(self.language))
                return
        path = self.save.path if self.save is not None else None
        loc_path = self.location.path if self.location is not None else None
        tab_index = 0
        try:
            tab_index = self.notebook.index(self.notebook.select())
        except Exception:
            pass
        self.language = code
        i18n.set_language(code)
        i18n.save_language(code)
        self._rebuild_ui(path, loc_path, tab_index)

    def _rebuild_ui(self, path: Optional[str], loc_path: Optional[str],
                    tab_index: int):
        for child in self.winfo_children():
            child.destroy()
        self.notebook = None
        self.save = None
        self.loc = None
        self.selected_info = None
        self.soldiers = []
        self.units = []
        self.items = []
        self.country_rows = []
        self._tree_objects = {}
        self._tree_loaded = set()
        self._dirty = False
        self.var_status.set("")
        self.var_dirty.set("")
        if loc_path and loc_path not in self._extra_locations:
            self._extra_locations.append(loc_path)
        self.initial_save = path
        self.initial_tab = None
        self._build_ui()
        self.reload_locations()
        if self.notebook is not None:
            tabs = self.notebook.tabs()
            if 0 <= tab_index < len(tabs):
                tab = tabs[tab_index]
                if self.notebook.tab(tab, "state") != "hidden":
                    self.notebook.select(tab)
                else:
                    self.notebook.select(self.tab_summary)

    # ------------------------------------------------------------------ utils
    def log(self, text: str, tag: str = "info"):
        if not hasattr(self, "log_text"):
            return
        self.log_text.configure(state="normal")
        stamp = time.strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{stamp}] {text}\n", tag)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _sort_tree(self, tree, col, reverse):
        items = [(tree.set(iid, col), iid) for iid in tree.get_children("")]

        def key(pair):
            value = pair[0]
            try:
                return (0, float(value.replace(",", ".")))
            except ValueError:
                return (1, value.lower())

        items.sort(key=key, reverse=reverse)
        for index, (_value, iid) in enumerate(items):
            tree.move(iid, "", index)
        tree.heading(col, command=lambda: self._sort_tree(tree, col, not reverse))

    def on_close(self):
        if self._dirty:
            answer = messagebox.askyesnocancel(
                T("Salir"), T("Hay cambios sin guardar. ¿Salir sin guardar?"),
                parent=self
            )
            if answer is None:
                return
            if answer is False:
                self.save_changes()
                if self._dirty:
                    return
        self.destroy()


def main():
    initial = None
    tab = None
    demo = False
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--tab" and i + 1 < len(args):
            tab = args[i + 1]
            i += 2
            continue
        if arg == "--demo":
            demo = True
            i += 1
            continue
        if not arg.startswith("-"):
            initial = arg
        i += 1
    app = XcomEditor(initial_save=initial, initial_tab=tab, demo=demo)
    app.mainloop()


if __name__ == "__main__":
    main()
