"""Tkinter front end."""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..models import Query
from ..config import MODEL_CATALOG
from ..sources import SOURCES
from ..runner import run
from .widgets import CarIcon, CarProgress

DEFAULT_MODELS = {"Outback", "RAV4", "CR-V", "CX-5", "Forester", "Crosstrek"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Car Scraper")
        self.geometry("780x700")
        self.stop_event = threading.Event()
        self.last_output = None
        self._build_widgets()

    # ---- layout ---------------------------------------------------------
    def _build_widgets(self):
        pad = {"padx": 8, "pady": 4}

        # numeric / text fields
        box = ttk.LabelFrame(self, text="Search")
        box.pack(fill="x", **pad)
        self.vars = {}
        fields = [
            ("Zip", "zip", "04103"), ("Radius (mi)", "radius", "150"),
            ("Max price ($)", "max_price", "18000"), ("Max miles", "max_miles", "110000"),
            ("Min year", "min_year", "2018"), ("Pages per source", "max_pages", "3"),
        ]
        for i, (label, key, default) in enumerate(fields):
            r, c = divmod(i, 3)
            ttk.Label(box, text=label).grid(row=r * 2, column=c, sticky="w", padx=8)
            self.vars[key] = tk.StringVar(value=default)
            ttk.Entry(box, textvariable=self.vars[key], width=16).grid(
                row=r * 2 + 1, column=c, sticky="w", padx=8, pady=(0, 6))
        box.columnconfigure(3, weight=1)
        CarIcon(box).grid(row=0, column=3, rowspan=4, sticky="e", padx=16)

        # sources
        sbox = ttk.LabelFrame(self, text="Sources")
        sbox.pack(fill="x", **pad)
        self.source_vars = {}
        for name in SOURCES:
            self.source_vars[name] = tk.BooleanVar(value=(name == "AutoTempest"))
            ttk.Checkbutton(sbox, text=name, variable=self.source_vars[name]).pack(
                side="left", padx=8, pady=4)

        # models
        mbox = ttk.LabelFrame(self, text="Models")
        mbox.pack(fill="x", **pad)
        self.model_vars = {}
        PER_ROW = 3                      # models per line; change to reflow
        for i, name in enumerate(MODEL_CATALOG):
            self.model_vars[name] = tk.BooleanVar(value=name in DEFAULT_MODELS)
            r, c = divmod(i, PER_ROW)
            ttk.Checkbutton(mbox, text=f"{MODEL_CATALOG[name].make} {name}",
                            variable=self.model_vars[name]).grid(
                row=r, column=c, sticky="w", padx=8, pady=4)

        # output + options
        obox = ttk.LabelFrame(self, text="Output")
        obox.pack(fill="x", **pad)
        self.output_var = tk.StringVar(value=os.path.join(os.getcwd(), "carscraper_results.xlsx"))
        ttk.Entry(obox, textvariable=self.output_var, width=70).pack(side="left", padx=8, pady=6)
        ttk.Button(obox, text="Browse...", command=self._browse).pack(side="left")
        self.headless_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(obox, text="Headless", variable=self.headless_var).pack(side="left", padx=12)

        # buttons
        bbox = ttk.Frame(self)
        bbox.pack(fill="x", **pad)
        self.run_btn = ttk.Button(bbox, text="Run", command=self._on_run)
        self.run_btn.pack(side="left", padx=4)
        self.stop_btn = ttk.Button(bbox, text="Stop", command=self._on_stop, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        self.open_btn = ttk.Button(bbox, text="Open results", command=self._open_results, state="disabled")
        self.open_btn.pack(side="left", padx=4)
        self.progress = CarProgress(bbox, width=260, height=36)
        self.progress.pack(side="right", padx=4)

        # log
        lbox = ttk.Frame(self)
        lbox.pack(fill="both", expand=True, **pad)
        self.log_text = tk.Text(lbox, height=14, state="disabled", wrap="word")
        sb = ttk.Scrollbar(lbox, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ---- actions --------------------------------------------------------
    def _browse(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel workbook", "*.xlsx")],
            initialfile="carscraper_results.xlsx")
        if path:
            self.output_var.set(path)

    def _read_query(self):
        """Read the widgets into a Query; show an error dialog and return None on bad input."""
        try:
            ints = {k: int(self.vars[k].get().replace(",", "").strip())
                    for k in ("radius", "max_price", "max_miles", "min_year", "max_pages")}
        except ValueError:
            messagebox.showerror("Invalid input", "Radius, price, miles, year and pages must be whole numbers.")
            return None
        zip_code = self.vars["zip"].get().strip()
        if not zip_code:
            messagebox.showerror("Invalid input", "Enter a zip code.")
            return None
        sources = [n for n, v in self.source_vars.items() if v.get()]
        models = [n for n, v in self.model_vars.items() if v.get()]
        if not sources or not models:
            messagebox.showerror("Nothing selected", "Select at least one source and one model.")
            return None
        return Query(zip_code=zip_code, models=models, sources=sources,
                     output_path=self.output_var.get().strip() or "carscraper_results.xlsx", **ints)

    def _on_run(self):
        query = self._read_query()
        if not query:
            return
        self.stop_event.clear()
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.open_btn.config(state="disabled")
        self.progress.start(15)
        threading.Thread(target=self._worker, args=(query, self.headless_var.get()),
                         daemon=True).start()

    def _worker(self, query: Query, headless: bool):
        """Runs in a background thread; only touches widgets through self.after()."""
        try:
            path = run(query, log=self._log, stop_event=self.stop_event, headless=headless)
            self.last_output = path
            self._log(f"Done: {path}")
        except Exception as e:
            self._log(f"ERROR: {e}")
        finally:
            self.after(0, self._finished)

    def _finished(self):
        self.progress.stop()
        self.run_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        if self.last_output and os.path.exists(self.last_output):
            self.open_btn.config(state="normal")

    def _on_stop(self):
        self.stop_event.set()
        self._log("Stop requested; finishing current page...")

    def _open_results(self):
        if self.last_output and os.path.exists(self.last_output):
            os.startfile(self.last_output)          # Windows

    def _log(self, message: str):
        """Thread-safe append to the log Text."""
        def append():
            self.log_text.config(state="normal")
            self.log_text.insert("end", message + "\n")
            self.log_text.see("end")
            self.log_text.config(state="disabled")
        self.after(0, append)


def launch():
    App().mainloop()
