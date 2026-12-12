#!/usr/bin/env python3
"""Raid Leader: preloaded loot list + one-click bid start, sent to EverQuest /rsay via pyperclip."""
from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from tkinter import ttk

import eqtyper

HERE = os.path.dirname(os.path.abspath(__file__))
ITEM_STRIP = "',?:!/;`"          # characters the bid bot can't handle in item names

# Plane of Time kill commands: (label shown in the app, argument of '.kill')
KILLS = [
    ("On time", "ontime"),
    ("Phase 1", "p1"),
    ("Phase 2", "p2"),
    ("Phase 3", "p3"),
    ("Tallon Zek", "potime_tallon"),
    ("Vallon Zek", "potime_vallon"),
    ("Saryrn", "Dommy_mommy"),
    ("Terris Thule", "Scary_terry"),
    ("Bertoxxulous", "bert"),
    ("Cazic Thule", "ernie"),
    ("Rallos Zek", "potime_rallos"),
    ("Innoruuk", "potime_innoruuk"),
    ("Quarm", "potime_quarm"),
]


def load_json(name: str) -> dict:
    try:
        with open(os.path.join(HERE, name), "r", encoding="utf-8-sig") as fp:
            return json.load(fp)
    except (OSError, ValueError):
        return {}


def bid_command(item: str, quantity: int) -> str:
    """The text typed after '/': '/rsay .bax <item>', or '/rsay .bax 2 <item>' for multiple drops."""
    item = "".join(c for c in item if c not in ITEM_STRIP).strip()
    return f"rsay .bax {quantity} {item}" if quantity > 1 else f"rsay .bax {item}"


class App:
    def __init__(self, root: tk.Tk, cfg: dict):
        self.root = root
        self.loot = load_json("loot.json").get("raids", {})
        self.typer = eqtyper.EqTyper(cfg.get("eq_window_title", "EverQuest"),
                                     lambda m: self.root.after(0, self.log, m))
        self._build()
        if not self.typer.available:
            self.log(f"Sending to EQ is off: {self.typer.why_unavailable()}")

    def _build(self):
        r = self.root
        r.title("Raid Leader - Bidding")
        r.geometry("420x800")
        r.minsize(360, 600)
        r.columnconfigure(0, weight=1)
        r.rowconfigure(3, weight=1)

        self.raid_var = tk.StringVar()
        self.item_var = tk.StringVar()
        self.qty_var = tk.StringVar(value="1")

        raid_box = ttk.Combobox(r, textvariable=self.raid_var, values=list(self.loot), state="readonly")
        raid_box.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        raid_box.bind("<<ComboboxSelected>>", lambda _e: self.on_raid_pick())

        bf = ttk.Frame(r)
        bf.grid(row=1, column=0, sticky="ew", padx=8)
        bf.columnconfigure(0, weight=1)
        self.boss_list = tk.Listbox(bf, height=7, exportselection=False, activestyle="none")
        self.boss_list.grid(row=0, column=0, sticky="ew")
        bs = ttk.Scrollbar(bf, command=self.boss_list.yview)
        bs.grid(row=0, column=1, sticky="ns")
        self.boss_list.configure(yscrollcommand=bs.set)
        self.boss_list.bind("<<ListboxSelect>>", lambda _e: self.on_boss_pick())

        ttk.Label(r, text="Click an item, set quantity, press Start bid").grid(row=2, column=0, sticky="w", padx=8, pady=(8, 2))
        itf = ttk.Frame(r)
        itf.grid(row=3, column=0, sticky="nsew", padx=8)
        itf.columnconfigure(0, weight=1)
        itf.rowconfigure(0, weight=1)
        self.loot_list = tk.Listbox(itf, exportselection=False, activestyle="none")
        self.loot_list.grid(row=0, column=0, sticky="nsew")
        isb = ttk.Scrollbar(itf, command=self.loot_list.yview)
        isb.grid(row=0, column=1, sticky="ns")
        self.loot_list.configure(yscrollcommand=isb.set)
        self.loot_list.bind("<<ListboxSelect>>", lambda _e: self.on_loot_pick())
        self.loot_list.bind("<Double-Button-1>", lambda _e: self.start_bid())

        ctl = ttk.Frame(r)
        ctl.grid(row=4, column=0, sticky="ew", padx=8, pady=8)
        ctl.columnconfigure(1, weight=1)
        ttk.Label(ctl, text="Item").grid(row=0, column=0)
        e = ttk.Entry(ctl, textvariable=self.item_var)
        e.grid(row=0, column=1, columnspan=3, sticky="ew", padx=6)
        e.bind("<Return>", lambda _e: self.start_bid())
        ttk.Label(ctl, text="Quantity").grid(row=1, column=0, pady=(6, 0))
        ttk.Spinbox(ctl, from_=1, to=3, width=4, state="readonly", textvariable=self.qty_var
                    ).grid(row=1, column=1, sticky="w", padx=6, pady=(6, 0))
        ttk.Style().configure("Accent.TButton", font=("Segoe UI", 11, "bold"))
        ttk.Button(ctl, text="Start bid", style="Accent.TButton", command=self.start_bid
                   ).grid(row=1, column=2, columnspan=2, sticky="e", pady=(6, 0), ipadx=12, ipady=4)

        kf = ttk.LabelFrame(r, text="Plane of Time kills")
        kf.grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 8))
        ttk.Style().configure("Sent.TCheckbutton", foreground="gray55")
        self.kill_vars = []          # (BooleanVar, kill arg, Checkbutton)
        self.kill_sent = set()       # args already sent; cleared per kill when it is unchecked
        for i, (label, arg) in enumerate(KILLS):
            var = tk.BooleanVar()
            btn = ttk.Checkbutton(kf, text=label, variable=var)
            btn.grid(row=i // 3, column=i % 3, sticky="w", padx=6, pady=1)
            var.trace_add("write", lambda *_a, v=var, a=arg, b=btn: self.on_kill_toggle(v, a, b))
            self.kill_vars.append((var, arg, btn))
        kb = ttk.Frame(kf)
        kb.grid(row=(len(KILLS) + 2) // 3, column=0, columnspan=3, sticky="ew", padx=6, pady=6)
        ttk.Button(kb, text="Clear", command=lambda: [v.set(False) for v, _, _ in self.kill_vars]).pack(side="left")
        ttk.Button(kb, text="Send kills", style="Accent.TButton", command=self.send_kills
                   ).pack(side="right", ipadx=12, ipady=2)

        self.console = tk.Text(r, height=4, state="disabled", wrap="word")
        self.console.grid(row=6, column=0, sticky="ew", padx=8, pady=(0, 8))

        if self.loot:
            self.raid_var.set(next(iter(self.loot)))
            self.on_raid_pick()
        else:
            self.loot_list.insert("end", "(no loot.json found)")

    def log(self, text: str):
        self.console.configure(state="normal")
        self.console.insert("end", text + "\n")
        self.console.see("end")
        self.console.configure(state="disabled")

    def on_raid_pick(self):
        self.boss_list.delete(0, "end")
        for name in ["All bosses"] + list(self.loot.get(self.raid_var.get(), {})):
            self.boss_list.insert("end", name)
        self.boss_list.selection_set(0)
        self.on_boss_pick()

    def on_boss_pick(self):
        bosses = self.loot.get(self.raid_var.get(), {})
        sel = self.boss_list.curselection()
        chosen = self.boss_list.get(sel[0]) if sel else "All bosses"
        items = bosses.get(chosen) or sorted({i for lst in bosses.values() for i in lst})
        self.loot_list.delete(0, "end")
        for item in items:
            self.loot_list.insert("end", item)

    def on_loot_pick(self):
        sel = self.loot_list.curselection()
        if sel:
            self.item_var.set(self.loot_list.get(sel[0]))

    def start_bid(self):
        item = self.item_var.get().strip()
        if not item:
            self.log("Pick or type an item first.")
            return
        try:
            qty = min(3, max(1, int(self.qty_var.get())))
        except ValueError:
            qty = 1
        cmd = bid_command(item, qty)
        if not self.typer.available:
            self.log(f"Not sent (EQ typing unavailable): /{cmd}")
            return
        self.typer.command(cmd)
        self.log(f"Sent: /{cmd}")
        self.qty_var.set("1")

    def on_kill_toggle(self, var, arg, btn):
        """Unchecking a sent kill re-arms it; sent kills stay checked but greyed."""
        if not var.get():
            self.kill_sent.discard(arg)
        btn.configure(style="Sent.TCheckbutton" if arg in self.kill_sent else "TCheckbutton")

    def send_kills(self):
        checked = [(arg, btn) for var, arg, btn in self.kill_vars if var.get()]
        if not checked:
            self.log("Tick at least one kill first.")
            return
        picked = [(a, b) for a, b in checked if a not in self.kill_sent]
        if not picked:
            self.log("Already sent. Uncheck and recheck a kill to send it again.")
            return
        for arg, btn in picked:
            cmd = f"rsay .kill {arg}"
            if not self.typer.available:
                self.log(f"Not sent (EQ typing unavailable): /{cmd}")
                continue
            self.typer.command(cmd)
            self.log(f"Sent: /{cmd}")
            self.kill_sent.add(arg)
            btn.configure(style="Sent.TCheckbutton")


def main():
    root = tk.Tk()
    App(root, load_json("config.json"))
    root.mainloop()


if __name__ == "__main__":
    sys.exit(main())
