"""Small modal dialogs used by the editor."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk
from typing import Callable, Optional

from . import i18n, saver
from .donation import DONATION_URL
from .equipment import EQUIP_NONE, ItemCatalog, read_inventory
from .hangar_data import ShipRow
from .model import Property, SaveFile, XString
from .perks import (
    CLASS_CHOICES, CLASS_TREES, CLASS_WEAPON, perk_description, perk_name,
    read_perks, tree_ids,
)
from .sections import (
    CountryRow, ItemRow, SoldierRow, UnitRow, _struct, _struct_prop,
)
from .theme import (
    ACCENT, AMBER, BG, BORDER, DANGER, FAINT, FG, MUTED, SURFACE, SURFACE_2,
    SURFACE_3, font,
)

__all__ = [
    "ValueDialog", "SoldierDialog", "ItemDialog", "CountryDialog",
    "PropertyDialog", "DonationDialog", "ShipDialog",
]


def T(text: str, **kwargs) -> str:
    return i18n.tr(text, **kwargs)


def center(win: tk.Toplevel, parent: tk.Misc):
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    w = min(max(win.winfo_reqwidth(), 480), max(480, screen_w - 40))
    h = min(win.winfo_reqheight(), max(420, screen_h - 90))
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + max(20, (parent.winfo_height() - h) // 3)
    x = max(0, min(x, screen_w - w - 20))
    y = max(0, min(y, screen_h - h - 40))
    win.geometry(f"{w}x{h}+{x}+{y}")
    win.lift()


class BaseDialog(tk.Toplevel):
    def __init__(self, parent, title: str, subtitle: str = "",
                 scrollable: bool = False):
        super().__init__(parent)
        self.configure(bg=BG)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.result = None
        self._parent = parent
        self._scrollable = scrollable

        head = tk.Frame(self, bg=SURFACE, padx=18, pady=14)
        head.pack(fill="x")
        tk.Label(head, text=title, bg=SURFACE, fg=FG, font=font(14, "bold"),
                 anchor="w").pack(fill="x")
        if subtitle:
            tk.Label(head, text=subtitle, bg=SURFACE, fg=MUTED, font=font(9),
                     anchor="w", justify="left").pack(fill="x", pady=(3, 0))

        if scrollable:
            shell = tk.Frame(self, bg=BG)
            shell.pack(fill="both", expand=True)
            self._canvas = tk.Canvas(shell, bg=BG, highlightthickness=0,
                                     bd=0)
            self._vsb = ttk.Scrollbar(shell, orient="vertical",
                                      command=self._canvas.yview)
            self._canvas.configure(yscrollcommand=self._vsb.set)
            self._canvas.pack(side="left", fill="both", expand=True)
            self._vsb.pack(side="right", fill="y")
            self.body = tk.Frame(self._canvas, bg=BG, padx=18, pady=14)
            self._body_window = self._canvas.create_window(
                (0, 0), window=self.body, anchor="nw")
            self.body.bind("<Configure>", self._sync_scrollregion)
            self._canvas.bind("<Configure>", self._resize_scroll_body)
            self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        else:
            self._canvas = None
            self.body = tk.Frame(self, bg=BG, padx=18, pady=14)
            self.body.pack(fill="both", expand=True)

        self.footer = tk.Frame(self, bg=BG, padx=18, pady=12)
        self.footer.pack(fill="x")
        self.error = tk.Label(self.footer, text="", bg=BG, fg=DANGER, font=font(9),
                              anchor="w", justify="left", wraplength=480)
        self.error.pack(side="left", fill="x", expand=True)
        ttk.Button(self.footer, text=T("Cancelar"), style="TButton",
                   command=self.cancel).pack(side="right", padx=(8, 0))
        ttk.Button(self.footer, text=T("Aplicar"), style="Accent.TButton",
                   command=self.ok).pack(side="right")

        self.bind("<Escape>", lambda e: self.cancel())
        self.bind("<Return>", lambda e: self.ok())
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.attributes("-topmost", True)

        def show():
            self._fit_scroll()
            center(self, parent)
            self.grab_set()
            self.focus_force()
        self.after(10, show)

    def _fit_scroll(self):
        if self._canvas is None:
            return
        self.update_idletasks()
        max_body = max(240, self.winfo_screenheight() - 240)
        self._canvas.configure(
            height=min(max(self.body.winfo_reqheight(), 200), max_body),
            width=max(self.body.winfo_reqwidth(), 520),
        )
        self.update_idletasks()

    def _sync_scrollregion(self, _event=None):
        if self._canvas is not None:
            self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _resize_scroll_body(self, event):
        if self._canvas is not None:
            self._canvas.itemconfigure(self._body_window, width=event.width)

    def _on_mousewheel(self, event):
        if self._canvas is None:
            return
        try:
            self._canvas.yview_scroll(int(-event.delta / 120) * 3, "units")
        except tk.TclError:
            pass

    def destroy(self):
        if getattr(self, "_scrollable", False):
            try:
                self.unbind_all("<MouseWheel>")
            except tk.TclError:
                pass
        super().destroy()

    def cancel(self):
        self.result = None
        self.destroy()

    def ok(self):
        try:
            self.result = self.apply()
        except Exception as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()

    def apply(self):
        return True

    def field(self, parent, row: int, label: str, widget, hint: str = ""):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        widget.grid(row=row, column=1, sticky="ew", pady=4)
        if hint:
            tk.Label(parent, text=hint, bg=BG, fg=MUTED, font=font(8),
                     anchor="w").grid(row=row + 1, column=1, sticky="w", pady=(0, 2))
        return widget


class DonationDialog(tk.Toplevel):
    """Small, optional donation prompt; never shown automatically."""

    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg=BG)
        self.title(T("Apoyar el proyecto"))
        self.resizable(False, False)
        self.transient(parent)

        head = tk.Frame(self, bg=SURFACE, padx=20, pady=16)
        head.pack(fill="x")
        tk.Label(head, text=T("Apoyar el proyecto"), bg=SURFACE, fg=FG,
                 font=font(14, "bold"), anchor="w").pack(fill="x")
        tk.Label(head, text=T("Donación voluntaria"), bg=SURFACE, fg=ACCENT,
                 font=font(9), anchor="w").pack(fill="x", pady=(3, 0))

        body = tk.Frame(self, bg=BG, padx=20, pady=16)
        body.pack(fill="both", expand=True)
        tk.Label(
            body,
            text=T("Esta aplicación es gratuita y seguirá siendo libre. Si te "
                   "resulta útil, puedes apoyar su desarrollo para seguir "
                   "mejorando el editor y crear nuevas herramientas."),
            bg=BG, fg=FG, font=font(9), anchor="w", justify="left",
            wraplength=430,
        ).pack(fill="x")
        tk.Label(
            body,
            text=T("Las donaciones son opcionales y no desbloquean funciones."),
            bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
            wraplength=430,
        ).pack(fill="x", pady=(8, 0))
        tk.Label(body, text=T("Gracias por usar el editor."), bg=BG, fg=MUTED,
                 font=font(8), anchor="w").pack(fill="x", pady=(10, 0))

        footer = tk.Frame(self, bg=BG, padx=20, pady=12)
        footer.pack(fill="x")
        ttk.Button(footer, text=T("Ahora no"), style="TButton",
                   command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(footer, text=T("Donar con PayPal"), style="Accent.TButton",
                   command=self._donate).pack(side="right")

        self.bind("<Escape>", lambda e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.attributes("-topmost", True)
        self.after(10, self._show)

    def _show(self):
        center(self, self.master)
        self.grab_set()
        self.focus_force()

    def _donate(self):
        try:
            if not webbrowser.open(DONATION_URL):
                raise RuntimeError("no browser")
        except Exception:
            messagebox.showerror(T("No se pudo abrir PayPal"),
                                 DONATION_URL, parent=self)
            return
        self.destroy()


class ValueDialog(BaseDialog):
    """Single scalar value."""

    def __init__(self, parent, title: str, label: str, value, kind: str = "int",
                 minimum=None, maximum=None):
        super().__init__(parent, title, label)
        self.kind = kind
        self.minimum = minimum
        self.maximum = maximum
        self.var = tk.StringVar(value=str(value))
        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        if kind == "bool":
            self.var = tk.BooleanVar(value=bool(value))
            w = ttk.Checkbutton(grid, variable=self.var, text=T("Activado"))
        else:
            w = ttk.Entry(grid, textvariable=self.var, width=32)
        self.field(grid, 0, label, w)
        self.after(30, lambda: w.focus_set() if kind != "bool" else None)

    def apply(self):
        raw = self.var.get()
        if self.kind == "int":
            try:
                value = int(raw, 10)
            except ValueError:
                raise ValueError(T("Introduce un número entero."))
            if self.minimum is not None and value < self.minimum:
                raise ValueError(T("El valor mínimo es {value}.", value=self.minimum))
            if self.maximum is not None and value > self.maximum:
                raise ValueError(T("El valor máximo es {value}.", value=self.maximum))
            return value
        if self.kind == "float":
            try:
                return float(raw.replace(",", "."))
            except ValueError:
                raise ValueError(T("Introduce un número válido."))
        if self.kind == "bool":
            return bool(self.var.get())
        return raw

    @classmethod
    def ask_int(cls, parent, title, label, value, minimum=None, maximum=None):
        dlg = cls(parent, title, label, value, "int", minimum, maximum)
        parent.wait_window(dlg)
        return dlg.result

    @classmethod
    def ask_float(cls, parent, title, label, value, minimum=None, maximum=None):
        dlg = cls(parent, title, label, value, "float", minimum, maximum)
        parent.wait_window(dlg)
        return dlg.result

    @classmethod
    def ask_text(cls, parent, title, label, value):
        dlg = cls(parent, title, label, value, "text")
        parent.wait_window(dlg)
        return dlg.result

    @classmethod
    def ask_bool(cls, parent, title, label, value):
        dlg = cls(parent, title, label, value, "bool")
        parent.wait_window(dlg)
        return dlg.result


class SoldierDialog(BaseDialog):
    def __init__(self, parent, save: SaveFile, row, loc, on_saved: Callable):
        tactical = isinstance(row, UnitRow)
        title = T("Editar unidad") if tactical else T("Editar soldado")
        subtitle = row.name if tactical else row.full_name
        if tactical and not row.is_alien:
            subtitle += "\n" + T(
                "En partidas tácticas, los nombres deben conservar la longitud.")
        super().__init__(parent, title, subtitle, scrollable=True)
        self.save = save
        self.row = row
        self.loc = loc
        self.on_saved = on_saved
        self.perk_data = None
        self.perk_class_enum = row.class_enum if not tactical else None
        self.class_var = None
        if not tactical:
            self.perk_data = read_perks(row.checkpoint)

        self.vars = {}
        self.columns = tk.Frame(self.body, bg=BG)
        self.columns.pack(fill="both", expand=True)
        self.content_col = tk.Frame(self.columns, bg=BG)
        self.content_col.pack(side="left", fill="both", expand=True)
        if not tactical:
            self.perks_col = tk.Frame(self.columns, bg=BG, width=330,
                                      highlightbackground=BORDER,
                                      highlightthickness=1)
            self.perks_col.pack(side="right", fill="y", padx=(18, 0))
        else:
            self.perks_col = None

        grid = tk.Frame(self.content_col, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(3, weight=1)

        soldier = row.soldier if tactical else row
        editable_identity = not (tactical and row.is_alien)
        r = 0
        if editable_identity:
            self._entry(grid, r, 0, T("Nombre"), "first", soldier.first)
            self._entry(grid, r, 2, T("Apellido"), "last", soldier.last)
            r += 1
            self._entry(grid, r, 0, T("Apodo"), "nick", soldier.nickname)
            self._rank_choices = [loc.rank(i) for i in range(8)]
            self._rank_codes = list(range(8))
            rank_combo = self._combo(
                grid, r, 2, T("Rango"), "rank", soldier.rank,
                self._rank_choices)
            rank_combo.bind("<<ComboboxSelected>>",
                            lambda e: self._on_rank_changed())
            r += 1
            if not tactical and row.class_enum == "eSC_None":
                labels = [T("Ninguna")] + [
                    loc.class_name(enum) for enum in CLASS_CHOICES
                    if enum != "eSC_None"]
                self._class_map = dict(zip(labels, CLASS_CHOICES))
                self.class_var = tk.StringVar(value=T("Ninguna"))
                tk.Label(grid, text=T("Clase"), bg=BG, fg=MUTED,
                         font=font(9), anchor="w").grid(
                    row=r, column=0, sticky="w", pady=4, padx=(0, 8))
                class_combo = ttk.Combobox(
                    grid, textvariable=self.class_var, values=labels,
                    state="readonly", width=20)
                class_combo.grid(row=r, column=1, sticky="ew", pady=4,
                                padx=(0, 14))
                class_combo.bind(
                    "<<ComboboxSelected>>",
                    lambda e: self._on_class_changed())
                r += 1
            self._int(grid, r, 0, "XP", "xp", soldier.xp, 0, 10_000_000)
            self._int(grid, r, 2, T("Bajas"), "kills", soldier.kills, 0, 1_000_000)
            r += 1
            if not tactical:
                self._int(grid, r, 0, T("Misiones"), "missions", soldier.missions, 0, 1_000_000)
                self._int(grid, r, 2, T("XP psiónico"), "psi_xp", soldier.psi_xp, 0, 10_000_000)
                r += 1
        else:
            tk.Label(grid, text=T("Unidad alienígena"), bg=BG, fg=AMBER,
                     font=font(10, "bold")).grid(row=0, column=0, columnspan=4,
                                                 sticky="w", pady=(0, 8))
            r = 1

        tk.Frame(self.content_col, bg=BORDER, height=1).pack(fill="x", pady=10)
        tk.Label(self.content_col, text=T("Estadísticas"), bg=BG, fg=ACCENT,
                 font=font(10, "bold"), anchor="w").pack(fill="x")
        tk.Label(
            self.content_col,
            text=T("PV base es la salud sin armadura. PV efectivos es la salud "
                   "con la armadura equipada. El mínimo registrado lo usa el "
                   "juego para calcular heridas, no es la vida actual."),
            bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
            wraplength=500,
        ).pack(fill="x", pady=(2, 6))
        stats = tk.Frame(self.content_col, bg=BG)
        stats.pack(fill="x")
        stats.columnconfigure(1, weight=1)
        stats.columnconfigure(3, weight=1)
        sr = 0
        if not tactical:
            self._stat(stats, sr, 0, T("PV base (sin armadura)"), "hp", row, 0)
            self._stat(stats, sr, 2, T("Puntería"), "aim", row, 1)
            sr += 1
            self._stat(stats, sr, 0, T("Voluntad"), "will", row, 7)
            if len(row.stats_props) > 3:
                self._stat(stats, sr, 2, T("Movilidad"), "mobility", row, 3)
            sr += 1
            if row.psi_rank_prop is not None:
                self._int(stats, sr, 0, T("Rango psiónico"), "psi_rank", row.psi_rank, 0, 10)
                sr += 1
        else:
            self._stat(stats, sr, 0, T("PV base (sin armadura)"), "hp", row, 0)
            self._stat(stats, sr, 2, T("Puntería"), "aim", row, 1)
            sr += 1
            self._stat(stats, sr, 0, T("Voluntad"), "will", row, 7)
            self._stat(stats, sr, 2, T("PV efectivos (con armadura)"), "cur_hp", row, 0, current=True)
            sr += 1
            if row.low_hp_prop is not None:
                self._readonly_stat(stats, sr, 0, T("PV mínimo registrado"),
                                    row.low_hp_prop.value)
                sr += 1

        self.catalog = None
        self.inventory = None
        self.equip_combos = {"large": [], "small": []}
        self.perk_vars = {}
        self.perk_rank_vars = {}
        self.perk_rank_choices = {}
        self.perk_rank_widgets = {}
        if not tactical:
            self._build_perks()
            self.catalog = ItemCatalog(loc)
            self.inventory = read_inventory(row.checkpoint, None)
            self._build_equipment()
        else:
            tk.Frame(self.content_col, bg=BORDER, height=1).pack(fill="x", pady=10)
            tk.Label(
                self.content_col,
                text=T("En una partida táctica el equipo real está en los actores "
                       "de arma de la misión. Aquí puedes editar estadísticas, "
                       "pero no el equipo táctico."),
                bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
                wraplength=500,
            ).pack(fill="x")
        self.after(40, self._first_focus)

    def _build_perks(self):
        parent = self.perks_col
        head = tk.Frame(parent, bg=BG)
        head.pack(fill="x", padx=10, pady=(10, 0))
        tk.Label(head, text=T("Habilidades"), bg=BG, fg=ACCENT,
                 font=font(10, "bold"), anchor="w").pack(side="left")
        ttk.Button(head, text=T("Reiniciar árbol"), style="Ghost.TButton",
                   command=self._reset_perk_tree).pack(side="right")
        tk.Label(
            parent,
            text=T("Clase: {class}", **{
                "class": self.loc.class_name(self.perk_class_enum) or T("Ninguna")}),
            bg=BG, fg=AMBER, font=font(8, "bold"), anchor="w",
        ).pack(fill="x", padx=10, pady=(3, 1))
        tk.Label(
            parent,
            text=T("Elige una habilidad por rango. Las habilidades adicionales "
                   "se conservan."),
            bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
            wraplength=300,
        ).pack(fill="x", padx=10, pady=(1, 2))
        tk.Label(
            parent,
            text=T("Solo se pueden editar habilidades hasta el rango actual."),
            bg=BG, fg=AMBER, font=font(8), anchor="w", justify="left",
            wraplength=300,
        ).pack(fill="x", padx=10, pady=(0, 6))
        tk.Label(
            parent,
            text=T("Pasa el cursor sobre una habilidad para ver su descripción."),
            bg=BG, fg=FAINT, font=font(8), anchor="w", justify="left",
            wraplength=300,
        ).pack(fill="x", padx=10, pady=(0, 4))

        self.perk_help_var = tk.StringVar(value="")
        selected = set(self.perk_data.selected)
        class_tree = CLASS_TREES.get(self.perk_class_enum, [])
        if class_tree:
            for rank, choices in class_tree:
                line = tk.Frame(parent, bg=BG)
                line.pack(fill="x", padx=10, pady=1)
                tk.Label(line, text=self.loc.rank(rank), bg=BG, fg=MUTED,
                         font=font(8, "bold"), anchor="nw", width=11).pack(
                    side="left", anchor="n")
                options = tk.Frame(line, bg=BG)
                options.pack(side="left", fill="x", expand=True)
                current = next((pid for pid in choices if pid in selected), 0)
                var = tk.IntVar(value=current)
                self.perk_rank_vars[rank] = var
                self.perk_rank_choices[rank] = choices
                widgets = []
                for perk_id in choices:
                    rb = ttk.Radiobutton(
                        options, text=perk_name(self.loc, perk_id),
                        variable=var, value=perk_id,
                        command=lambda pid=perk_id: self._show_perk_help(pid))
                    rb.pack(anchor="w", pady=0)
                    rb.bind("<Enter>", lambda e, pid=perk_id: self._show_perk_help(pid))
                    widgets.append(rb)
                self.perk_rank_widgets[rank] = widgets
        else:
            tk.Label(parent, text=T("Esta clase no tiene un árbol de "
                                    "habilidades conocido."),
                     bg=BG, fg=MUTED, font=font(8), anchor="w",
                     wraplength=300).pack(fill="x", padx=10, pady=(2, 4))

        known = set(tree_ids(self.perk_class_enum))
        extras = [pid for pid in self.perk_data.selected if pid not in known]
        if extras:
            tk.Label(parent, text=T("Otras habilidades"), bg=BG, fg=AMBER,
                     font=font(8, "bold"), anchor="w").pack(
                fill="x", padx=10, pady=(8, 2))
            for perk_id in extras:
                var = tk.BooleanVar(value=True)
                self.perk_vars[perk_id] = var
                ttk.Checkbutton(
                    parent, text=perk_name(self.loc, perk_id),
                    variable=var, style="TCheckbutton").pack(
                    anchor="w", padx=18, pady=1)

        help_box = tk.Frame(parent, bg=SURFACE_2, height=104, width=310)
        help_box.pack(fill="x", padx=10, pady=(8, 10))
        help_box.pack_propagate(False)
        tk.Label(help_box, textvariable=self.perk_help_var, bg=SURFACE_2,
                 fg=MUTED, font=font(8), anchor="nw", justify="left",
                 wraplength=292).pack(fill="both", expand=True, padx=8, pady=6)
        initial = next((pid for _rank, choices in class_tree
                        for pid in choices if pid in selected), None)
        if initial is not None:
            self._show_perk_help(initial)
        self._apply_perk_gating()

    def _on_class_changed(self):
        if self.class_var is None or self.perks_col is None:
            return
        self.perk_class_enum = self._class_map.get(
            self.class_var.get(), "eSC_None")
        for child in self.perks_col.winfo_children():
            child.destroy()
        self.perk_vars = {}
        self.perk_rank_vars = {}
        self.perk_rank_choices = {}
        self.perk_rank_widgets = {}
        self._build_perks()

    def _on_rank_changed(self):
        self._apply_perk_gating()

    def _apply_perk_gating(self):
        try:
            rank = self._rank_codes[self._rank_choices.index(
                self.vars["rank"].get())]
        except (KeyError, ValueError):
            return
        for tier, widgets in self.perk_rank_widgets.items():
            enabled = 0 < rank and tier <= rank
            for widget in widgets:
                try:
                    widget.state(["!disabled"] if enabled else ["disabled"])
                except tk.TclError:
                    pass
            if not enabled:
                var = self.perk_rank_vars.get(tier)
                if var is not None:
                    var.set(0)

    def _show_perk_help(self, perk_id: int):
        text = perk_description(self.loc, perk_id)
        self.perk_help_var.set(text or T("Sin descripción disponible."))

    def _reset_perk_tree(self):
        for var in self.perk_rank_vars.values():
            var.set(0)

    def _build_equipment(self):
        tk.Frame(self.content_col, bg=BORDER, height=1).pack(fill="x", pady=10)
        tk.Label(self.content_col, text=T("Equipo"), bg=BG, fg=ACCENT,
                 font=font(10, "bold"), anchor="w").pack(fill="x")
        tk.Label(
            self.content_col,
            text=T("Armadura, pistola, armas y objetos. Los objetos deben existir "
                   "en la partida; el editor no comprueba el inventario de la base."),
            bg=BG, fg=MUTED, font=font(8), anchor="w", justify="left",
            wraplength=500,
        ).pack(fill="x", pady=(2, 8))

        top = tk.Frame(self.content_col, bg=BG)
        top.pack(fill="x")
        top.columnconfigure(1, weight=1)
        top.columnconfigure(3, weight=1)
        self.equip_combos["armor"] = self._equip_combo(
            top, 0, 0, T("Armadura"), self.catalog.armors,
            self.inventory.armor_id,
        )
        self.equip_combos["pistol"] = self._equip_combo(
            top, 0, 2, T("Pistola"), self.catalog.pistols,
            self.inventory.pistol_id,
        )

        for key, title, prop_list, ids, count_prop, count, choices in (
            ("large", T("Ranuras grandes"), self.inventory.large_props,
             self.inventory.large_ids, self.inventory.num_large_prop,
             self.inventory.large_count, self.catalog.weapons),
            ("small", T("Ranuras pequeñas"), self.inventory.small_props,
             self.inventory.small_ids, self.inventory.num_small_prop,
             self.inventory.small_count, self.catalog.small_items),
        ):
            frame = tk.Frame(self.content_col, bg=BG)
            frame.pack(fill="x", pady=(8, 0))
            head = tk.Frame(frame, bg=BG)
            head.pack(fill="x")
            tk.Label(head, text=title, bg=BG, fg=ACCENT, font=font(9, "bold"),
                     anchor="w").pack(side="left")
            var = tk.StringVar(value=str(max(0, min(16, count))))
            spin = ttk.Spinbox(head, from_=0, to=16, width=4,
                               textvariable=var,
                               command=lambda k=key: self._rebuild_equipment_slots(k))
            spin.pack(side="right", padx=(6, 0))
            spin.bind("<FocusOut>", lambda e, k=key: self._rebuild_equipment_slots(k))
            spin.bind("<Return>", lambda e, k=key: self._rebuild_equipment_slots(k))
            tk.Label(head, text=T("Ranuras"), bg=BG, fg=MUTED,
                     font=font(8)).pack(side="right")
            self.equip_combos[f"{key}_count"] = var
            slots = tk.Frame(frame, bg=BG)
            slots.pack(fill="x", pady=(4, 0))
            self.equip_combos[f"{key}_frame"] = slots
            self.equip_combos[f"{key}_props"] = prop_list
            self.equip_combos[f"{key}_ids"] = ids
            self.equip_combos[f"{key}_choices"] = choices
            self._rebuild_equipment_slots(key)

    def _equip_combo(self, parent, row, col, label, items, current):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=3,
                                  padx=(0, 8))
        values = self.catalog.choices(items)
        current_text = self.catalog.choice_for(current, items)
        if current_text not in values:
            values.append(current_text)
        var = tk.StringVar(value=current_text)
        combo = ttk.Combobox(parent, textvariable=var, values=values,
                             state="readonly", width=26)
        combo.grid(row=row, column=col + 1, sticky="ew", pady=3, padx=(0, 14))
        return var

    def _rebuild_equipment_slots(self, key: str):
        frame = self.equip_combos.get(f"{key}_frame")
        if frame is None:
            return
        # Preserve current selections while rebuilding.
        old = []
        for var in self.equip_combos.get(key, []):
            old.append(var.get())
        for child in frame.winfo_children():
            child.destroy()
        self.equip_combos[key] = []
        try:
            count = max(0, min(16, int(self.equip_combos[f"{key}_count"].get())))
        except ValueError:
            count = 0
        shown = max(4, count)
        props = self.equip_combos[f"{key}_props"]
        ids = self.equip_combos[f"{key}_ids"]
        choices = self.equip_combos[f"{key}_choices"]
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(3, weight=1)
        for index in range(shown):
            current = ids[index] if index < len(ids) else EQUIP_NONE
            if index < len(old) and old[index]:
                current_text = old[index]
            else:
                current_text = self.catalog.choice_for(current, choices)
            values = self.catalog.choices(choices)
            if current_text not in values:
                values.append(current_text)
            row = index // 2
            col = 0 if index % 2 == 0 else 2
            prefix = T("Arma {n}", n=index + 1) if key == "large" else T("Objeto {n}", n=index + 1)
            tk.Label(frame, text=prefix, bg=BG, fg=MUTED, font=font(8),
                     anchor="w").grid(row=row, column=col, sticky="w", pady=2,
                                      padx=(0, 4))
            var = tk.StringVar(value=current_text)
            combo = ttk.Combobox(frame, textvariable=var, values=values,
                                 state="readonly", width=23)
            combo.grid(row=row, column=col + 1, sticky="ew", pady=2, padx=(0, 12))
            self.equip_combos[key].append(var)

    def _first_focus(self):
        def walk(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Entry):
                    child.focus_set()
                    return True
                if walk(child):
                    return True
            return False

        walk(self.body)

    def _entry(self, parent, row, col, label, key, value):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=value or "")
        ttk.Entry(parent, textvariable=var, width=22).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = var

    def _int(self, parent, row, col, label, key, value, minimum, maximum):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=str(value))
        ttk.Entry(parent, textvariable=var, width=14).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = (var, minimum, maximum)

    def _combo(self, parent, row, col, label, key, value, choices):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=choices[value] if 0 <= value < len(choices) else "")
        cb = ttk.Combobox(parent, textvariable=var, values=choices,
                          state="readonly", width=20)
        cb.grid(row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = var
        return cb

    def _readonly_stat(self, parent, row, col, label, value):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        tk.Label(parent, text=str(value), bg=SURFACE_2, fg=MUTED,
                 font=font(9), anchor="w", padx=6).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))

    def _stat(self, parent, row, col, label, key, rowdata, index, current=False):
        props = rowdata.current_props if current else rowdata.stats_props
        value = 0
        if index < len(props):
            value = props[index].value
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=str(value))
        ttk.Entry(parent, textvariable=var, width=14).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = (var, 0, 100000, index, current)

    def apply(self):
        save = self.save
        row = self.row
        soldier = row.soldier if isinstance(row, UnitRow) else row
        editable_identity = not (isinstance(row, UnitRow) and row.is_alien)

        if editable_identity:
            for key, prop in (
                ("first", soldier.first_prop), ("last", soldier.last_prop),
                ("nick", soldier.nick_prop),
            ):
                if prop is not None:
                    saver.set_string(save, prop.value, self.vars[key].get())
            rank = self.vars["rank"].get()
            if soldier.rank_prop is not None:
                saver.set_int(save, soldier.rank_prop, self._rank_codes[
                    self._rank_choices.index(rank)])
            if self.class_var is not None:
                new_class = self._class_map.get(self.class_var.get(), "eSC_None")
                if new_class != row.class_enum:
                    soldier_struct = _struct(row.checkpoint, "m_kSoldier")
                    class_struct = _struct(soldier_struct, "kClass")
                    etype = _struct_prop(class_struct, "eType")
                    weapon = _struct_prop(class_struct, "eWeaponType")
                    class_name = _struct_prop(class_struct, "strName")
                    if etype is not None:
                        saver.set_enum_name_resize(save, etype, new_class)
                    if weapon is not None:
                        saver.set_enum_name_resize(
                            save, weapon, CLASS_WEAPON.get(new_class, "eWP_None"))
                    if class_name is not None and class_name.value is not None:
                        saver.set_string(
                            save, class_name.value,
                            self.loc.class_name(new_class) or T("Ninguna"))
                    row.class_enum = new_class
                    row.class_name = self.loc.class_name(new_class)
            for key, prop in (
                ("xp", soldier.xp_prop), ("kills", soldier.kills_prop),
                ("missions", soldier.missions_prop), ("psi_xp", soldier.psi_xp_prop),
                ("psi_rank", soldier.psi_rank_prop),
            ):
                if key in self.vars and prop is not None:
                    var, lo, hi = self.vars[key]
                    saver.set_int(save, prop, self._parse(var, lo, hi))

        def set_stat(key, props):
            if key not in self.vars:
                return
            var, lo, hi, index, current = self.vars[key]
            prop_list = self.row.current_props if current else (
                self.row.stats_props if isinstance(self.row, UnitRow) else self.row.stats_props)
            if index < len(prop_list):
                saver.set_int(save, prop_list[index], self._parse(var, lo, hi))

        for key in ("hp", "aim", "will", "mobility"):
            if key in self.vars:
                var, lo, hi, index, current = self.vars[key]
                if not isinstance(row, UnitRow):
                    prop = row.stats_props[index] if index < len(row.stats_props) else None
                else:
                    prop = (row.stats_props[index] if index < len(row.stats_props)
                            else None)
                if prop is not None:
                    saver.set_int(save, prop, self._parse(var, lo, hi))
        if isinstance(row, UnitRow):
            for key in ("cur_hp",):
                if key in self.vars:
                    var, lo, hi, index, current = self.vars[key]
                    if index < len(row.current_props):
                        saver.set_int(save, row.current_props[index],
                                      self._parse(var, lo, hi))
        if self.perk_data is not None:
            for rank, choices in self.perk_rank_choices.items():
                chosen = self.perk_rank_vars[rank].get()
                for perk_id in choices:
                    prop = self.perk_data.prop_for(perk_id)
                    if prop is not None:
                        saver.set_int(save, prop, 1 if perk_id == chosen else 0)
            for perk_id, var in self.perk_vars.items():
                prop = self.perk_data.prop_for(perk_id)
                if prop is not None:
                    saver.set_int(save, prop, 1 if var.get() else 0)
        if self.catalog is not None and self.inventory is not None:
            inv = self.inventory
            if inv.armor_prop is not None:
                saver.set_int(save, inv.armor_prop,
                              self.catalog.id_from_choice(
                                  self.equip_combos["armor"].get(),
                                  self.catalog.armors))
            if inv.pistol_prop is not None:
                saver.set_int(save, inv.pistol_prop,
                              self.catalog.id_from_choice(
                                  self.equip_combos["pistol"].get(),
                                  self.catalog.pistols))
            for key, count_prop, props in (
                ("large", inv.num_large_prop, inv.large_props),
                ("small", inv.num_small_prop, inv.small_props),
            ):
                try:
                    count = int(self.equip_combos[f"{key}_count"].get())
                except ValueError:
                    raise ValueError(T("Introduce un número entero."))
                count = max(0, min(len(props), count))
                if count_prop is not None:
                    saver.set_int(save, count_prop, count)
                choices = self.equip_combos[f"{key}_choices"]
                for index, var in enumerate(self.equip_combos.get(key, [])):
                    if index >= len(props):
                        break
                    saver.set_int(save, props[index],
                                  self.catalog.id_from_choice(var.get(), choices))
        self.on_saved()
        return True

    def _parse(self, var, lo, hi):
        try:
            value = int(var.get(), 10)
        except ValueError:
            raise ValueError(T("Introduce un número entero."))
        if value < lo or value > hi:
            raise ValueError(T("El valor debe estar entre {lo} y {hi}.",
                               lo=lo, hi=hi))
        return value


class ShipDialog(BaseDialog):
    """Aircraft callsign, current HP and assigned weapon."""

    def __init__(self, parent, save: SaveFile, row: ShipRow, loc,
                 on_saved: Callable):
        super().__init__(parent, T("Editar nave"), row.callsign)
        self.save = save
        self.row = row
        self.loc = loc
        self.on_saved = on_saved
        self.vars = {}

        form = tk.Frame(self.body, bg=BG)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)
        self._entry(form, 0, 0, T("Indicativo"), "callsign", row.callsign)
        self._int(form, 0, 2, T("PV actuales"), "hp", row.hp, 0, 100000)
        tk.Label(form, text=T("Tipo"), bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=1, column=0, sticky="w", pady=4)
        tk.Label(form, text=row.type_name, bg=BG, fg=FG, font=font(9),
                 anchor="w").grid(row=1, column=1, sticky="w", pady=4)
        tk.Label(form, text=T("Estado"), bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=1, column=2, sticky="w", pady=4)
        tk.Label(form, text=row.status_name, bg=BG, fg=FG, font=font(9),
                 anchor="w").grid(row=1, column=3, sticky="w", pady=4)

        tk.Label(form, text=T("Arma"), bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=2, column=0, sticky="w", pady=4)
        labels = [label for _enum, label in row.weapon_choices]
        self._weapon_map = {label: enum for enum, label in row.weapon_choices}
        current = next((label for enum, label in row.weapon_choices
                        if enum == row.weapon_enum), row.weapon_name)
        if current not in labels:
            labels.append(current)
            self._weapon_map[current] = row.weapon_enum
        self.weapon_var = tk.StringVar(value=current)
        ttk.Combobox(form, textvariable=self.weapon_var, values=labels,
                     state="readonly", width=28).grid(
            row=2, column=1, columnspan=3, sticky="ew", pady=4, padx=(0, 14))

        info = tk.Frame(self.body, bg=BG)
        info.pack(fill="x", pady=(10, 0))
        tk.Label(info, text=T("PV máximos: {value}", value=row.max_hp),
                 bg=BG, fg=MUTED, font=font(8), anchor="w").pack(side="left")
        tk.Label(info, text=T("Bajas: {value}", value=row.kills),
                 bg=BG, fg=MUTED, font=font(8), anchor="w").pack(
            side="left", padx=(16, 0))
        if row.hours_down:
            tk.Label(info, text=T("Horas en reparación: {value}",
                                  value=row.hours_down),
                     bg=BG, fg=AMBER, font=font(8), anchor="w").pack(
                side="left", padx=(16, 0))

    def _entry(self, parent, row, col, label, key, value):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=value or "")
        ttk.Entry(parent, textvariable=var, width=22).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = var

    def _int(self, parent, row, col, label, key, value, minimum, maximum):
        tk.Label(parent, text=label, bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=row, column=col, sticky="w", pady=4,
                                  padx=(0, 8))
        var = tk.StringVar(value=str(value))
        ttk.Entry(parent, textvariable=var, width=14).grid(
            row=row, column=col + 1, sticky="ew", pady=4, padx=(0, 14))
        self.vars[key] = (var, minimum, maximum)

    def _parse(self, var, lo, hi):
        try:
            value = int(var.get().strip(), 10)
        except ValueError:
            raise ValueError(T("Introduce un número entero."))
        if value < lo or value > hi:
            raise ValueError(T("El valor debe estar entre {lo} y {hi}.",
                               lo=lo, hi=hi))
        return value

    def apply(self):
        callsign = self.vars["callsign"].get().strip()
        if self.row.callsign_prop is not None:
            saver.set_string(self.save, self.row.callsign_prop.value, callsign)
        var, lo, hi = self.vars["hp"]
        if self.row.hp_prop is not None:
            saver.set_int(self.save, self.row.hp_prop, self._parse(var, lo, hi))
        weapon = self._weapon_map.get(self.weapon_var.get(), self.row.weapon_enum)
        if self.row.weapon_prop is not None and weapon != self.row.weapon_enum:
            saver.set_enum_name_resize(self.save, self.row.weapon_prop, weapon)
        self.on_saved()
        return True


class ItemDialog(BaseDialog):
    def __init__(self, parent, save: SaveFile, row: ItemRow, on_saved: Callable):
        super().__init__(parent, T("Editar objeto"), row.name)
        self.save = save
        self.row = row
        self.on_saved = on_saved
        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        self.var = tk.StringVar(value=str(row.count))
        ttk.Entry(grid, textvariable=self.var, width=18).grid(
            row=0, column=1, sticky="w")
        tk.Label(grid, text=T("Cantidad"), bg=BG, fg=MUTED, font=font(9),
                 anchor="w").grid(row=0, column=0, padx=(0, 12))
        if row.archive_count is not None:
            tk.Label(grid, text=T("Total histórico") + f": {row.archive_count}",
                     bg=BG, fg=MUTED, font=font(9)).grid(
                row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def apply(self):
        try:
            value = int(self.var.get(), 10)
        except ValueError:
            raise ValueError(T("Introduce un número entero."))
        if value < 0 or value > 1_000_000:
            raise ValueError(T("Cantidad fuera de rango."))
        saver.set_number_element(self.save, self.row.element, value)
        self.on_saved()
        return True


class CountryDialog(BaseDialog):
    def __init__(self, parent, save: SaveFile, row: CountryRow, on_saved: Callable):
        super().__init__(parent, T("Editar país"), row.name)
        self.save = save
        self.row = row
        self.on_saved = on_saved
        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        self.funding = tk.StringVar(value=str(row.funding))
        self.panic = tk.StringVar(value=str(row.panic))
        self.satellite = tk.BooleanVar(value=row.satellite)
        tk.Label(grid, text=T("Financiación"), bg=BG, fg=MUTED, font=font(9)).grid(
            row=0, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(grid, textvariable=self.funding, width=16).grid(
            row=0, column=1, sticky="w", pady=4)
        tk.Label(grid, text=T("Pánico (0-5)"), bg=BG, fg=MUTED, font=font(9)).grid(
            row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(grid, textvariable=self.panic, width=16).grid(
            row=1, column=1, sticky="w", pady=4)
        ttk.Checkbutton(grid, text=T("Satélite"), variable=self.satellite).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def apply(self):
        try:
            funding = int(self.funding.get(), 10)
            panic = int(self.panic.get(), 10)
        except ValueError:
            raise ValueError(T("Introduce un número entero."))
        if panic < 0 or panic > 5:
            raise ValueError(T("El pánico debe estar entre 0 y 5."))
        if self.row.funding_prop is not None:
            saver.set_int(self.save, self.row.funding_prop, funding)
        if self.row.panic_prop is not None:
            saver.set_int(self.save, self.row.panic_prop, panic)
        if self.row.satellite_prop is not None:
            saver.set_bool(self.save, self.row.satellite_prop, bool(self.satellite.get()))
        self.on_saved()
        return True


class PropertyDialog(BaseDialog):
    """Edit a leaf from the generic data tree."""

    def __init__(self, parent, save: SaveFile, prop: Property, on_saved: Callable,
                 array_element=None):
        kind = prop.kind
        self.save = save
        self.prop = prop
        self.element = array_element
        self.on_saved = on_saved
        label = prop.name
        if array_element is not None:
            label = f"{prop.name} [{getattr(array_element, 'index', '')}]"
        super().__init__(parent, T("Editar valor"), label)
        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        self.kind = "text"
        self.var = None
        if kind == "IntProperty":
            self.kind = "int"
            self.var = tk.StringVar(value=str(prop.value))
            w = ttk.Entry(grid, textvariable=self.var, width=24)
        elif kind == "FloatProperty":
            self.kind = "float"
            self.var = tk.StringVar(value=str(prop.value))
            w = ttk.Entry(grid, textvariable=self.var, width=24)
        elif kind == "BoolProperty":
            self.kind = "bool"
            self.var = tk.BooleanVar(value=bool(prop.value))
            w = ttk.Checkbutton(grid, variable=self.var, text=T("Activado"))
        elif kind == "StrProperty":
            self.kind = "string"
            self.var = tk.StringVar(value=prop.value.text if prop.value else "")
            w = ttk.Entry(grid, textvariable=self.var, width=42)
        elif kind == "NameProperty":
            self.kind = "name"
            self.var = tk.StringVar(value=str(prop.value))
            w = ttk.Entry(grid, textvariable=self.var, width=32)
        elif kind == "ObjectProperty":
            self.kind = "object"
            self.var = tk.StringVar(value=str(prop.value))
            w = ttk.Entry(grid, textvariable=self.var, width=24)
        elif kind == "ByteProperty":
            if prop.enum_type == "None":
                self.kind = "int"
                self.var = tk.StringVar(value=str(prop.value))
                w = ttk.Entry(grid, textvariable=self.var, width=24)
            else:
                self.kind = "enum"
                self.var = tk.StringVar(value=prop.enum_value.name if prop.enum_value else "")
                self.number_var = tk.StringVar(value=str(prop.enum_value.number if prop.enum_value else 0))
                w = tk.Frame(grid, bg=BG)
                ttk.Entry(w, textvariable=self.var, width=26).pack(side="left")
                tk.Label(w, text=" nº", bg=BG, fg=MUTED, font=font(8)).pack(side="left")
                ttk.Entry(w, textvariable=self.number_var, width=8).pack(side="left", padx=(2, 0))
        elif kind == "ArrayProperty" and array_element is not None:
            self.kind = "int"
            self.var = tk.StringVar(value=str(array_element.value))
            w = ttk.Entry(grid, textvariable=self.var, width=24)
        else:
            self.kind = "readonly"
            w = tk.Label(grid, text=T("Este valor no se puede editar directamente."),
                         bg=BG, fg=MUTED, font=font(9))
        self.field(grid, 0, label, w)

    def apply(self):
        if self.kind == "readonly":
            return True
        if self.kind == "int":
            try:
                value = int(self.var.get(), 10)
            except ValueError:
                raise ValueError(T("Introduce un número entero."))
            if self.element is not None:
                if self.prop.array_kind == "objects":
                    saver.set_object_element(self.save, self.element, value)
                else:
                    saver.set_number_element(self.save, self.element, value)
            elif self.prop.kind == "ByteProperty":
                saver.set_enum_number(self.save, self.prop, value)
            else:
                saver.set_int(self.save, self.prop, value)
        elif self.kind == "float":
            try:
                value = float(self.var.get().replace(",", "."))
            except ValueError:
                raise ValueError(T("Introduce un número válido."))
            saver.set_float(self.save, self.prop, value)
        elif self.kind == "bool":
            saver.set_bool(self.save, self.prop, bool(self.var.get()))
        elif self.kind == "string":
            saver.set_string(self.save, self.prop.value, self.var.get())
        elif self.kind == "name":
            saver.set_name_text(self.save, self.prop, self.var.get())
        elif self.kind == "object":
            try:
                saver.set_object(self.save, self.prop, int(self.var.get(), 10))
            except ValueError:
                raise ValueError(T("Introduce un índice de actor válido."))
        elif self.kind == "enum":
            try:
                number = int(self.number_var.get(), 10)
            except ValueError:
                raise ValueError(T("El número del enum debe ser entero."))
            saver.set_enum_number(self.save, self.prop, number)
        self.on_saved()
        return True
