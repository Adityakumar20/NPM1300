import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports


def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Draw a smooth rounded rectangle on a Tkinter Canvas."""
    points = [
        x1 + radius, y1, x1 + radius, y1,
        x2 - radius, y1, x2 - radius, y1, x2, y1,
        x2, y1 + radius, x2, y1 + radius,
        x2, y2 - radius, x2, y2 - radius, x2, y2,
        x2 - radius, y2, x2 - radius, y2,
        x1 + radius, y2, x1 + radius, y2, x1, y2,
        x1, y2 - radius, x1, y2 - radius,
        x1, y1 + radius, x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class CustomRingGauge(tk.Canvas):
    """Circular radial arc gauge displaying estimated SOC percentage."""

    def __init__(self, master, size=88, bg="#ffffff", **kwargs):
        super().__init__(master, width=size, height=size, bg=bg, highlightthickness=0, **kwargs)
        self.size = size
        self.pct = 0
        self.redraw()

    def set_value(self, pct):
        pct = max(0, min(100, int(pct)))
        if pct != self.pct:
            self.pct = pct
            self.redraw()

    def redraw(self):
        self.delete("all")
        cx, cy = self.size / 2, self.size / 2
        r = (self.size - 18) / 2
        self.create_arc(cx - r, cy - r, cx + r, cy + r, start=-30, extent=-240,
                        style="arc", outline="#e2e8f0", width=8)
        if self.pct > 0:
            color = "#10b981" if self.pct > 50 else ("#4f46e5" if self.pct > 20 else "#ef4444")
            self.create_arc(cx - r, cy - r, cx + r, cy + r, start=-30,
                            extent=-240 * (self.pct / 100.0), style="arc", outline=color, width=8)
        self.create_text(cx, cy - 4, text=f"{self.pct}%", font=("Segoe UI", 14, "bold"), fill="#0f172a")
        self.create_text(cx, cy + 14, text="SOC", font=("Segoe UI", 8, "bold"), fill="#94a3b8")


class LiveSparklineChart(tk.Canvas):
    """Real-time scrolling waveform showing VBAT & IBAT telemetry."""

    def __init__(self, master, width=220, height=74, bg="#ffffff", **kwargs):
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        self.vbat_history = []
        self.ibat_history = []
        self.max_points = 45
        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def _on_resize(self, event):
        if event.width > 40 and event.height > 30:
            self.width = event.width
            self.height = event.height
            self.redraw()

    def add_data(self, vbat, ibat):
        self.vbat_history.append(vbat)
        self.ibat_history.append(ibat)
        if len(self.vbat_history) > self.max_points:
            self.vbat_history.pop(0)
            self.ibat_history.pop(0)
        self.redraw()

    def redraw(self):
        self.delete("all")
        draw_rounded_rect(self, 2, 2, self.width - 2, self.height - 2,
                          radius=8, fill="#f8fafc", outline="#e2e8f0")
        for y_line in range(18, self.height - 8, 16):
            self.create_line(6, y_line, self.width - 6, y_line, fill="#e2e8f0", dash=(2, 4))

        if len(self.vbat_history) < 2:
            self.create_text(self.width / 2, self.height / 2, text="Waiting for telemetry...",
                             font=("Segoe UI", 8), fill="#94a3b8")
            return

        dx = (self.width - 16) / (self.max_points - 1)
        v_pts, i_pts = [], []
        for idx, (v, curr) in enumerate(zip(self.vbat_history, self.ibat_history)):
            x = 8 + idx * dx
            nv = max(0.0, min(1.0, (v - 2.8) / 1.7))
            ni = max(0.0, min(1.0, (curr + 300.0) / 1100.0))
            v_pts.extend([x, (self.height - 10) - nv * (self.height - 22)])
            i_pts.extend([x, (self.height - 10) - ni * (self.height - 22)])

        if len(v_pts) >= 4:
            self.create_line(v_pts, fill="#4f46e5", width=2, smooth=True)
        if len(i_pts) >= 4:
            self.create_line(i_pts, fill="#10b981", width=2, smooth=True)

        self.create_text(24, 10, text="VBAT", font=("Segoe UI", 7, "bold"), fill="#4f46e5")
        self.create_text(58, 10, text="IBAT", font=("Segoe UI", 7, "bold"), fill="#10b981")


class ScrollableTab(tk.Frame):
    """Scrollable container for dense control tabs."""

    def __init__(self, master, bg="#f8fafc"):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.vbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.vbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.inner_id, width=e.width))
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class NPM1300GUI(tk.Tk):
    """Full-feature Nordic nPM1300 PMIC Workstation GUI."""

    VTERM_VALUES = ["3500", "3550", "3600", "3650", "4000", "4050", "4100",
                    "4150", "4200", "4250", "4300", "4350", "4400", "4450"]
    VOUT_VALUES = [str(v) for v in range(1000, 3400, 100)]
    VBUS_ILIM_VALUES = [str(i) for i in range(100, 1600, 100)]
    GPIO_PIN_CHOICES = ["None (SW Only)", "GPIO 0 (SW2)", "GPIO 1 (SW3)",
                        "GPIO 2 (SW4)", "GPIO 3", "GPIO 4"]
    GPIO_MODES = [
        "0: Input", "1: Input High", "2: Input Low",
        "3: Input Rising Event", "4: Input Falling Event",
        "5: IRQ Output", "6: Reset Output", "7: Power-Fail Warn Output",
        "8: Output High", "9: Output Low",
    ]
    LED_MODES = ["0: Charger Error", "1: Charging Status", "2: Host Control", "3: Disabled"]
    POF_THRESHOLDS = ["0: 2.8 V", "1: 2.6 V", "2: 2.7 V", "3: 2.9 V", "4: 3.0 V",
                      "5: 3.1 V", "6: 3.2 V", "7: 3.3 V", "8: 3.4 V", "9: 3.5 V"]
    TIMER_MODES = ["0: Boot Monitor", "1: Watchdog Warn", "2: Watchdog Reset",
                   "3: General Purpose", "4: Wakeup Timer"]
    SHPHLD_DEBOUNCE = ["0: 16 ms", "1: 32 ms", "2: 64 ms", "3: 96 ms (Default)",
                       "4: 304 ms", "5: 608 ms", "6: 1008 ms", "7: 3008 ms"]

    def __init__(self):
        super().__init__()
        self.title("Nordic nPM1300 PMIC Full-Control Workstation v6.0")
        self.geometry("1320x960")
        self.minsize(1100, 780)

        self.ser = None
        self.running = False
        self.read_thread = None
        self.rgb_demo_running = False
        self.rgb_step = 0

        # Theme Tokens
        self.BG_APP = "#f8fafc"
        self.BG_HEADER = "#ffffff"
        self.BG_CARD = "#ffffff"
        self.BORDER_COLOR = "#e2e8f0"
        self.TEXT_MAIN = "#0f172a"
        self.TEXT_MUTED = "#64748b"
        self.TEXT_SUB = "#94a3b8"

        self.COLOR_INDIGO = "#4f46e5"
        self.COLOR_INDIGO_BG = "#eef2ff"
        self.COLOR_EMERALD = "#059669"
        self.COLOR_EMERALD_BG = "#ecfdf5"
        self.COLOR_BLUE = "#2563eb"
        self.COLOR_BLUE_BG = "#eff6ff"
        self.COLOR_ROSE = "#e11d48"
        self.COLOR_ROSE_BG = "#fff1f2"
        self.COLOR_AMBER = "#d97706"
        self.COLOR_AMBER_BG = "#fffbeb"
        self.COLOR_PURPLE = "#7c3aed"

        self.configure(bg=self.BG_APP)
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self._apply_custom_theme()

        self.current_tab = "charger"
        self.frames = {}
        self.gpio_states = [1, 1, 1, 1, 1]

        self._build_header()
        self._build_dashboard_hero()
        self._build_main_supply_and_gpio_bar()
        self._build_navigation_tabs()
        self._build_tab_content_area()
        self._build_diagnostic_console()
        self.switch_tab("charger")

    def _apply_custom_theme(self):
        self.style.configure(".", background=self.BG_APP, foreground=self.TEXT_MAIN, font=("Segoe UI", 9))
        self.style.configure("TFrame", background=self.BG_APP)
        self.style.configure("TCombobox", fieldbackground="#ffffff", background="#f1f5f9",
                             foreground=self.TEXT_MAIN, borderwidth=1, relief="solid")
        self.style.map("TCombobox", fieldbackground=[("readonly", "#ffffff")])
        self.style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(10, 5),
                             borderwidth=0, relief="flat", background="#e2e8f0", foreground=self.TEXT_MAIN)
        self.style.map("TButton", background=[("active", "#cbd5e1")])
        for name, bg, active in [
            ("Primary.TButton", self.COLOR_INDIGO, "#4338ca"),
            ("Success.TButton", self.COLOR_EMERALD, "#047857"),
            ("Danger.TButton", self.COLOR_ROSE, "#be123c"),
            ("Blue.TButton", self.COLOR_BLUE, "#1d4ed8"),
            ("Amber.TButton", self.COLOR_AMBER, "#b45309"),
        ]:
            self.style.configure(name, font=("Segoe UI", 9, "bold"), padding=(11, 5),
                                 borderwidth=0, background=bg, foreground="#ffffff")
            self.style.map(name, background=[("active", active)])

    # =========================================================================
    # TOP HEADER, TELEMETRY HERO & MASTER CIRCUIT SUPPLY BAR
    # =========================================================================

    def _build_header(self):
        header = tk.Frame(self, bg=self.BG_HEADER, highlightbackground=self.BORDER_COLOR,
                          highlightthickness=1, padx=18, pady=9)
        header.pack(fill=tk.X, side=tk.TOP)

        brand = tk.Frame(header, bg=self.BG_HEADER)
        brand.pack(side=tk.LEFT)
        tk.Label(brand, text="⚡", bg=self.COLOR_INDIGO_BG, fg=self.COLOR_INDIGO,
                 font=("Segoe UI", 14), width=2).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(brand, text="Nordic nPM1300 PMIC Workstation", bg=self.BG_HEADER,
                 fg=self.TEXT_MAIN, font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT)
        tk.Label(brand, text="v6.0 FULL LAB", bg=self.COLOR_INDIGO, fg="#ffffff",
                 font=("Segoe UI", 8, "bold"), padx=6, pady=2).pack(side=tk.LEFT, padx=8)

        serial_box = tk.Frame(header, bg=self.BG_HEADER)
        serial_box.pack(side=tk.RIGHT)
        self.lbl_conn_status = tk.Label(serial_box, text="● DISCONNECTED", bg=self.BG_APP,
                                        fg=self.TEXT_MUTED, font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        self.lbl_conn_status.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(serial_box, text="Port:", bg=self.BG_HEADER, fg=self.TEXT_MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=3)
        self.port_combo = ttk.Combobox(serial_box, width=12, state="readonly")
        self.port_combo.pack(side=tk.LEFT, padx=3)
        self.refresh_ports()
        ttk.Button(serial_box, text="🔄", width=3, command=self.refresh_ports).pack(side=tk.LEFT, padx=2)
        self.btn_connect = ttk.Button(serial_box, text="Connect", style="Primary.TButton",
                                      command=self.toggle_connection)
        self.btn_connect.pack(side=tk.LEFT, padx=(6, 4))
        ttk.Button(serial_box, text="Poll Now", command=lambda: self.send_cmd("GET:STATUS")).pack(side=tk.LEFT, padx=2)

    def _hero_card(self, parent, col, accent, title, padx=(2, 2)):
        frame = tk.Frame(parent, bg=self.BG_CARD, highlightbackground=self.BORDER_COLOR,
                         highlightthickness=1, padx=12, pady=8)
        frame.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Frame(frame, bg=accent, height=3).pack(fill=tk.X, side=tk.TOP, pady=(0, 5))
        tk.Label(frame, text=title, bg=self.BG_CARD, fg=self.TEXT_MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        return frame

    def _build_dashboard_hero(self):
        hero = tk.Frame(self, bg=self.BG_APP, padx=18, pady=8)
        hero.pack(fill=tk.X)
        hero.columnconfigure((0, 1, 2, 3), weight=1, uniform="card")

        # Card 1: Battery SOC, VBAT, VSYS, Die Temp
        c1 = self._hero_card(hero, 0, self.COLOR_INDIGO, "BATTERY SOC, VBAT & VSYS", padx=(0, 4))
        c1_body = tk.Frame(c1, bg=self.BG_CARD)
        c1_body.pack(fill=tk.BOTH, expand=True, pady=2)
        self.ring_gauge = CustomRingGauge(c1_body, size=82, bg=self.BG_CARD)
        self.ring_gauge.pack(side=tk.LEFT, padx=(0, 8))
        c1_txt = tk.Frame(c1_body, bg=self.BG_CARD)
        c1_txt.pack(side=tk.LEFT, fill=tk.Y)
        self.lbl_vbat = tk.Label(c1_txt, text="--.--- V", bg=self.BG_CARD, fg=self.COLOR_INDIGO,
                                 font=("Segoe UI", 15, "bold"))
        self.lbl_vbat.pack(anchor="w")
        self.lbl_vbat_sub = tk.Label(c1_txt, text="VTERM: 4.20V", bg=self.BG_CARD,
                                     fg=self.TEXT_MUTED, font=("Segoe UI", 8))
        self.lbl_vbat_sub.pack(anchor="w")
        self.lbl_vsys_temp = tk.Label(c1_txt, text="VSYS: --.--V | Die: --°C", bg=self.BG_CARD,
                                      fg=self.TEXT_SUB, font=("Segoe UI", 8, "bold"))
        self.lbl_vsys_temp.pack(anchor="w", pady=(2, 0))

        # Card 2: Current & Power
        c2 = self._hero_card(hero, 1, self.COLOR_EMERALD, "BATTERY CURRENT, POWER & NTC")
        self.lbl_ibat = tk.Label(c2, text="--.-- mA", bg=self.BG_CARD, fg=self.COLOR_EMERALD,
                                 font=("Segoe UI", 16, "bold"))
        self.lbl_ibat.pack(anchor="w", pady=(2, 1))
        self.lbl_ibat_sub = tk.Label(c2, text="State: Idle / Standby", bg=self.BG_CARD,
                                     fg=self.TEXT_MUTED, font=("Segoe UI", 8, "bold"))
        self.lbl_ibat_sub.pack(anchor="w")
        self.lbl_pwr = tk.Label(c2, text="Power: 0.0 mW | NTC ADC: --", bg=self.BG_CARD,
                                fg=self.TEXT_SUB, font=("Segoe UI", 8))
        self.lbl_pwr.pack(anchor="w", pady=(2, 0))

        # Card 3: Sparkline
        c3 = self._hero_card(hero, 2, self.COLOR_PURPLE, "LIVE VBAT / IBAT WAVEFORM")
        self.sparkline = LiveSparklineChart(c3, width=210, height=68, bg=self.BG_CARD)
        self.sparkline.pack(fill=tk.BOTH, expand=True, pady=2)

        # Card 4: VBUS & Faults
        c4 = self._hero_card(hero, 3, self.COLOR_BLUE, "CHARGER, VBUS & HEALTH", padx=(4, 0))
        self.lbl_mode = tk.Label(c4, text="OFF / DISCONNECTED", bg=self.BG_APP, fg=self.TEXT_MUTED,
                                 font=("Segoe UI", 9, "bold"), padx=6, pady=2)
        self.lbl_mode.pack(anchor="w", pady=(2, 2))
        self.lbl_vbus = tk.Label(c4, text="VBUS: --.---V (Draw: --mA) | CC: --",
                                 bg=self.BG_CARD, fg=self.COLOR_BLUE, font=("Segoe UI", 8, "bold"))
        self.lbl_vbus.pack(anchor="w")
        self.lbl_err = tk.Label(c4, text="Fault: 0 | RstCause: 0", bg=self.BG_CARD,
                                fg=self.COLOR_EMERALD, font=("Segoe UI", 8))
        self.lbl_err.pack(anchor="w", pady=(1, 0))

    def _build_main_supply_and_gpio_bar(self):
        # 1. Master Main Circuit Supply Switcher + Rail Status Pills
        sup_bar = tk.Frame(self, bg=self.BG_CARD, highlightbackground=self.COLOR_INDIGO,
                           highlightthickness=1, padx=14, pady=6)
        sup_bar.pack(fill=tk.X, padx=18, pady=(0, 6))

        tk.Label(sup_bar, text="⚡ MAIN CIRCUIT SUPPLY SWITCH:", bg=self.BG_CARD,
                 fg=self.COLOR_INDIGO, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 6))

        self.cbo_main_rail = ttk.Combobox(
            sup_bar,
            values=["LDSW1", "LDSW2", "BUCK1", "BUCK2", "ALL_LOADS"],
            width=12, state="readonly"
        )
        self.cbo_main_rail.set("LDSW1")
        self.cbo_main_rail.pack(side=tk.LEFT, padx=4)

        ttk.Button(sup_bar, text="POWER ON", style="Success.TButton",
                   command=lambda: self.send_cmd(f"SET:MAIN:{self.cbo_main_rail.get()}:ON")).pack(side=tk.LEFT, padx=3)
        ttk.Button(sup_bar, text="POWER OFF", style="Danger.TButton",
                   command=lambda: self.send_cmd(f"SET:MAIN:{self.cbo_main_rail.get()}:OFF")).pack(side=tk.LEFT, padx=3)
        ttk.Button(sup_bar, text="CYCLE (300ms)", style="Amber.TButton",
                   command=lambda: self.send_cmd(f"SET:MAIN:{self.cbo_main_rail.get()}:CYCLE:300")).pack(side=tk.LEFT, padx=3)

        self.rail_pills = {}
        pill_box = tk.Frame(sup_bar, bg=self.BG_CARD)
        pill_box.pack(side=tk.RIGHT)
        for rail in ["BUCK1", "BUCK2", "LDSW1", "LDSW2", "SHPHLD"]:
            lbl = tk.Label(pill_box, text=f"{rail}: --", bg="#f1f5f9", fg=self.TEXT_MUTED,
                           font=("Segoe UI", 8, "bold"), padx=8, pady=3)
            lbl.pack(side=tk.LEFT, padx=3)
            self.rail_pills[rail] = lbl

        # 2. GPIO / EK Push-Button Monitor Bar
        gpio_bar = tk.Frame(self, bg=self.BG_CARD, highlightbackground=self.BORDER_COLOR,
                            highlightthickness=1, padx=14, pady=5)
        gpio_bar.pack(fill=tk.X, padx=18, pady=(0, 8))
        tk.Label(gpio_bar, text="EK BUTTONS & GPIO MONITOR:", bg=self.BG_CARD,
                 fg=self.TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 8))
        self.lbl_gpios = []
        for name in ["SW2 (GPIO 0)", "SW3 (GPIO 1)", "SW4 (GPIO 2)", "GPIO 3", "GPIO 4"]:
            lbl = tk.Label(gpio_bar, text=f"● {name}: HIGH (1)", bg="#f1f5f9",
                           fg=self.TEXT_MUTED, font=("Segoe UI", 8, "bold"), padx=8, pady=2)
            lbl.pack(side=tk.LEFT, padx=3)
            self.lbl_gpios.append(lbl)

    # =========================================================================
    # NAVIGATION & TAB CREATION
    # =========================================================================

    def _build_navigation_tabs(self):
        nav = tk.Frame(self, bg=self.BG_APP, padx=18)
        nav.pack(fill=tk.X)
        self.btn_tabs = {}
        tabs = [
            ("charger", "🔋 Charger & VBUS"),
            ("buck", "⚡ Buck (BUCK1/2)"),
            ("ldsw", "🔌 Load Switch / LDO"),
            ("gpio_led", "🎛️ GPIO & LEDs"),
            ("sys_timer", "🛡️ POF, Timer & Power"),
            ("reg_lab", "🔬 Register Lab & Wiring"),
        ]
        for tid, title in tabs:
            btn = tk.Button(nav, text=title, font=("Segoe UI", 9, "bold"), bg="#e2e8f0",
                            fg=self.TEXT_MUTED, bd=0, padx=12, pady=6, cursor="hand2",
                            command=lambda t=tid: self.switch_tab(t))
            btn.pack(side=tk.LEFT, padx=(0, 4))
            self.btn_tabs[tid] = btn

    def _build_tab_content_area(self):
        self.tab_container = tk.Frame(self, bg=self.BG_APP, padx=18, pady=6)
        self.tab_container.pack(fill=tk.BOTH, expand=True)

        self.frames = {
            "charger": self._create_charger_tab(),
            "buck": self._create_buck_tab(),
            "ldsw": self._create_ldsw_tab(),
            "gpio_led": self._create_gpio_led_tab(),
            "sys_timer": self._create_sys_timer_tab(),
            "reg_lab": self._create_reg_lab_tab(),
        }

    def switch_tab(self, tab_id):
        self.current_tab = tab_id
        for tid, btn in self.btn_tabs.items():
            if tid == tab_id:
                btn.config(bg=self.BG_CARD, fg=self.COLOR_INDIGO, relief="solid", bd=1)
            else:
                btn.config(bg="#e2e8f0", fg=self.TEXT_MUTED, relief="flat", bd=0)
        for tid, frame in self.frames.items():
            if tid == tab_id:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()

    def _card(self, parent, title):
        card = tk.Frame(parent, bg=self.BG_CARD, highlightbackground=self.BORDER_COLOR,
                        highlightthickness=1, padx=14, pady=9)
        card.pack(fill=tk.X, pady=(0, 8))
        tk.Label(card, text=title, bg=self.BG_CARD, fg=self.COLOR_INDIGO,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 6))
        return card

    # --- TAB 1: CHARGER & VBUS ---
    def _create_charger_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner

        c1 = self._card(p, "Charger Master Control & Fault Recovery")
        r1 = tk.Frame(c1, bg=self.BG_CARD); r1.pack(fill=tk.X)
        ttk.Button(r1, text="ENABLE CHARGER", style="Primary.TButton",
                   command=lambda: self.send_cmd("SET:CHG:ENABLE")).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(r1, text="DISABLE CHARGER", style="Danger.TButton",
                   command=lambda: self.send_cmd("SET:CHG:DISABLE")).pack(side=tk.LEFT, padx=5)
        ttk.Button(r1, text="⚡ FORCE RESTART", style="Success.TButton",
                   command=lambda: self.send_cmd("SET:CHG:RESTART")).pack(side=tk.LEFT, padx=5)
        ttk.Button(r1, text="Clear Charger Errors",
                   command=lambda: self.send_cmd("SET:CHG:CLRERR")).pack(side=tk.LEFT, padx=5)

        c2 = self._card(p, "Charge Current (ICHG: 32–800 mA) & Termination Voltage (VTERM: 3.50–4.45 V)")
        r2a = tk.Frame(c2, bg=self.BG_CARD); r2a.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r2a, text="ICHG (mA):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.cbo_ichg = ttk.Combobox(r2a, values=["32", "64", "100", "200", "300", "400", "500", "650", "800"], width=7)
        self.cbo_ichg.set("200"); self.cbo_ichg.pack(side=tk.LEFT, padx=5)
        ttk.Button(r2a, text="Apply ICHG", style="Primary.TButton",
                   command=self.apply_charge_current).pack(side=tk.LEFT, padx=(0, 10))
        for val in ["32", "100", "200", "400", "500", "800"]:
            ttk.Button(r2a, text=f"{val}mA", command=lambda v=val: self._preset_ichg(v)).pack(side=tk.LEFT, padx=2)

        r2b = tk.Frame(c2, bg=self.BG_CARD); r2b.pack(fill=tk.X)
        tk.Label(r2b, text="VTERM (mV):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.cbo_vterm = ttk.Combobox(r2b, values=self.VTERM_VALUES, width=7, state="readonly")
        self.cbo_vterm.set("4200"); self.cbo_vterm.pack(side=tk.LEFT, padx=5)
        ttk.Button(r2b, text="Apply VTERM", style="Primary.TButton",
                   command=self.apply_termination_voltage).pack(side=tk.LEFT, padx=(0, 10))
        for label, mv in [("3.60V LiFePO4", "3600"), ("4.20V Li-Ion", "4200"), ("4.35V Li-HV", "4350")]:
            ttk.Button(r2b, text=label, command=lambda v=mv: self._preset_vterm(v)).pack(side=tk.LEFT, padx=2)

        c3 = self._card(p, "Advanced Charger Parameters (Trickle, ITERM, Discharge Limit, NTC & Auto-Recharge)")
        r3 = tk.Frame(c3, bg=self.BG_CARD); r3.pack(fill=tk.X)
        tk.Label(r3, text="Trickle V:", bg=self.BG_CARD).pack(side=tk.LEFT)
        ttk.Button(r3, text="2.9V", command=lambda: self.send_cmd("SET:CHG:TRICKLE:2900")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3, text="2.5V", command=lambda: self.send_cmd("SET:CHG:TRICKLE:2500")).pack(side=tk.LEFT, padx=(2, 10))
        tk.Label(r3, text="ITERM:", bg=self.BG_CARD).pack(side=tk.LEFT)
        ttk.Button(r3, text="10%", command=lambda: self.send_cmd("SET:CHG:ITERM:10")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3, text="20%", command=lambda: self.send_cmd("SET:CHG:ITERM:20")).pack(side=tk.LEFT, padx=(2, 10))
        tk.Label(r3, text="Discharge Limit:", bg=self.BG_CARD).pack(side=tk.LEFT)
        ttk.Button(r3, text="200mA", command=lambda: self.send_cmd("SET:CHG:DISCH:200")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3, text="1000mA", command=lambda: self.send_cmd("SET:CHG:DISCH:1000")).pack(side=tk.LEFT, padx=2)

        r3b = tk.Frame(c3, bg=self.BG_CARD); r3b.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(r3b, text="NTC Check: OFF (EK No-NTC)",
                   command=lambda: self.send_cmd("SET:CHG:NTC:0")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3b, text="NTC Check: ON (10kΩ)",
                   command=lambda: self.send_cmd("SET:CHG:NTC:1")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3b, text="Auto-Recharge: ON",
                   command=lambda: self.send_cmd("SET:CHG:RECHARGE:1")).pack(side=tk.LEFT, padx=(10, 2))
        ttk.Button(r3b, text="Auto-Recharge: OFF",
                   command=lambda: self.send_cmd("SET:CHG:RECHARGE:0")).pack(side=tk.LEFT, padx=2)
        ttk.Button(r3b, text="Low-VBAT Chg: ON",
                   command=lambda: self.send_cmd("SET:CHG:LOWBAT:1")).pack(side=tk.LEFT, padx=(10, 2))

        c4 = self._card(p, "USB VBUS Input Current Limit & Suspend (SYSREG)")
        r4 = tk.Frame(c4, bg=self.BG_CARD); r4.pack(fill=tk.X)
        tk.Label(r4, text="VBUS Limit (mA):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.cbo_vbus_ilim = ttk.Combobox(r4, values=self.VBUS_ILIM_VALUES, width=7, state="readonly")
        self.cbo_vbus_ilim.set("1000"); self.cbo_vbus_ilim.pack(side=tk.LEFT, padx=5)
        ttk.Button(r4, text="Apply VBUS Limit", style="Primary.TButton",
                   command=self.apply_vbus_limit).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Button(r4, text="VBUS Suspend ON", style="Danger.TButton",
                   command=lambda: self.send_cmd("SET:VBUS:SUSPEND:1")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r4, text="VBUS Normal (Resume)", style="Success.TButton",
                   command=lambda: self.send_cmd("SET:VBUS:SUSPEND:0")).pack(side=tk.LEFT, padx=3)

        return tab

    # --- TAB 2: BUCK 1 & 2 ---
    def _create_buck_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner
        self.buck_widgets = {}

        info = self._card(p, "Important EK Note: VDDIO Reference on P18")
        tk.Label(info, text="By default on nPM1300-EK, P18 connects VOUT2 -> VDDIO (I2C & GPIO supply). "
                            "Do NOT disable BUCK2 unless P18 jumper is moved to VOUT1 or VDDIO is supplied externally (min 1.7V)!",
                 bg=self.BG_CARD, fg=self.COLOR_AMBER, font=("Segoe UI", 8, "bold"), wraplength=1050, justify="left").pack(anchor="w")

        for b, default_mv in [(1, "1800"), (2, "3000")]:
            card = self._card(p, f"BUCK {b} Step-Down Regulator (200 mA max, 1.0 V – 3.3 V)")
            r1 = tk.Frame(card, bg=self.BG_CARD); r1.pack(fill=tk.X, pady=(0, 5))
            ttk.Button(r1, text=f"ENABLE BUCK{b}", style="Primary.TButton",
                       command=lambda n=b: self.send_cmd(f"SET:BUCK{n}:ENABLE")).pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(r1, text=f"DISABLE BUCK{b}", style="Danger.TButton",
                       command=lambda n=b: self.send_cmd(f"SET:BUCK{n}:DISABLE")).pack(side=tk.LEFT, padx=4)

            tk.Label(r1, text="Normal mV:", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(12, 3))
            cbo_v = ttk.Combobox(r1, values=self.VOUT_VALUES, width=6, state="readonly")
            cbo_v.set(default_mv); cbo_v.pack(side=tk.LEFT, padx=3)
            ttk.Button(r1, text="Set VOUT", style="Primary.TButton",
                       command=lambda n=b, c=cbo_v: self.send_cmd(f"SET:BUCK{n}:VOUT:{c.get()}")).pack(side=tk.LEFT, padx=3)

            tk.Label(r1, text="Retention mV:", bg=self.BG_CARD).pack(side=tk.LEFT, padx=(10, 3))
            cbo_ret = ttk.Combobox(r1, values=self.VOUT_VALUES, width=6, state="readonly")
            cbo_ret.set("1200"); cbo_ret.pack(side=tk.LEFT, padx=3)
            ttk.Button(r1, text="Set VRET",
                       command=lambda n=b, c=cbo_ret: self.send_cmd(f"SET:BUCK{n}:VRET:{c.get()}")).pack(side=tk.LEFT, padx=3)

            lbl_hw = tk.Label(r1, text="Status: --", bg=self.COLOR_INDIGO_BG, fg=self.COLOR_INDIGO,
                              font=("Segoe UI", 8, "bold"), padx=8, pady=3)
            lbl_hw.pack(side=tk.RIGHT)

            r2 = tk.Frame(card, bg=self.BG_CARD); r2.pack(fill=tk.X, pady=(2, 4))
            tk.Label(r2, text="Mode:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
            for mode in ["AUTO", "PWM", "PFM"]:
                ttk.Button(r2, text=mode,
                           command=lambda n=b, m=mode: self.send_cmd(f"SET:BUCK{n}:MODE:{m}")).pack(side=tk.LEFT, padx=2)
            ttk.Button(r2, text="Pull-Down ON",
                       command=lambda n=b: self.send_cmd(f"SET:BUCK{n}:PD:1")).pack(side=tk.LEFT, padx=(12, 2))
            ttk.Button(r2, text="Pull-Down OFF",
                       command=lambda n=b: self.send_cmd(f"SET:BUCK{n}:PD:0")).pack(side=tk.LEFT, padx=2)

            r3 = tk.Frame(card, bg=self.BG_CARD); r3.pack(fill=tk.X)
            tk.Label(r3, text="GPIO HW Trigger:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
            cbo_fn = ttk.Combobox(r3, values=["EN", "RET", "PWM"], width=5, state="readonly")
            cbo_fn.set("EN"); cbo_fn.pack(side=tk.LEFT, padx=2)
            cbo_gp = ttk.Combobox(r3, values=self.GPIO_PIN_CHOICES, width=15, state="readonly")
            cbo_gp.current(0); cbo_gp.pack(side=tk.LEFT, padx=4)
            inv_var = tk.BooleanVar(value=False)
            tk.Checkbutton(r3, text="Invert", variable=inv_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
            ttk.Button(r3, text="Bind GPIO",
                       command=lambda n=b, fn=cbo_fn, gp=cbo_gp, iv=inv_var:
                       self.send_cmd(f"SET:BUCK{n}:GPIO:{fn.get()}:{gp.current()}:{1 if iv.get() else 0}")).pack(side=tk.LEFT, padx=4)

            self.buck_widgets[b] = {"lbl": lbl_hw}
        return tab

    # --- TAB 3: LOAD SWITCH / LDO ---
    def _create_ldsw_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner
        self.ldsw_widgets = {}

        tip = self._card(p, "Using LDSW1 / LDSW2 as Your Main Circuit Power Switch (P8 & P15/P16 Jumpers)")
        tk.Label(tip, text="• Load Switch Mode (up to 100 mA, 200 mΩ): Passes input from P8 IN1/IN2 (or VOUT1/2 via P15 pins 1-2 / 3-4) directly to P8 OUT1/OUT2. Remove P16 bypass cap jumpers!\n"
                           "• LDO Mode (up to 50 mA, 1.0–3.3 V): Regulated output on P8 OUT1/OUT2 (requires VIN >= 2.6V). Place bypass cap jumpers on P16 (pins 3-4 for LDO1, 1-2 for LDO2).\n"
                           "• For external circuit supply on P8 OUT1/OUT2, remove the onboard EK resistor load jumpers on P15 pins 5-6 (34.8Ω) and 7-8 (18kΩ).",
                 bg=self.BG_CARD, fg=self.TEXT_MUTED, font=("Segoe UI", 8), justify="left").pack(anchor="w")

        for ch, default_mv in [(1, "1800"), (2, "3300")]:
            card = self._card(p, f"Channel {ch}: LOADSW{ch} (100 mA Switch) / LDO{ch} (50 mA Regulator)")
            r1 = tk.Frame(card, bg=self.BG_CARD); r1.pack(fill=tk.X, pady=(0, 6))
            ttk.Button(r1, text=f"ENABLE CH{ch}", style="Success.TButton",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:ENABLE")).pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(r1, text=f"DISABLE CH{ch}", style="Danger.TButton",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:DISABLE")).pack(side=tk.LEFT, padx=4)

            ttk.Button(r1, text="Mode: LOAD SWITCH", style="Blue.TButton",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:TYPE:LDSW")).pack(side=tk.LEFT, padx=(12, 3))
            ttk.Button(r1, text="Mode: LDO", style="Primary.TButton",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:TYPE:LDO")).pack(side=tk.LEFT, padx=3)

            lbl_st = tk.Label(r1, text="Status: OFF", bg="#f1f5f9", fg=self.TEXT_MUTED,
                              font=("Segoe UI", 8, "bold"), padx=8, pady=3)
            lbl_st.pack(side=tk.RIGHT)

            r2 = tk.Frame(card, bg=self.BG_CARD); r2.pack(fill=tk.X, pady=(0, 6))
            tk.Label(r2, text="LDO VOUT (mV):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
            cbo_v = ttk.Combobox(r2, values=self.VOUT_VALUES, width=6, state="readonly")
            cbo_v.set(default_mv); cbo_v.pack(side=tk.LEFT, padx=4)
            ttk.Button(r2, text="Set LDO V", style="Primary.TButton",
                       command=lambda c=ch, cv=cbo_v: self.send_cmd(f"SET:LDSW{c}:VOUT:{cv.get()}")).pack(side=tk.LEFT, padx=(0, 12))

            tk.Label(r2, text="Soft-Start:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
            for ss_lbl, ss_ma in [("OFF", 0), ("25mA", 25), ("50mA", 50), ("75mA", 75), ("100mA", 100)]:
                ttk.Button(r2, text=ss_lbl,
                           command=lambda c=ch, m=ss_ma: self.send_cmd(f"SET:LDSW{c}:SS:{m}")).pack(side=tk.LEFT, padx=2)

            r3 = tk.Frame(card, bg=self.BG_CARD); r3.pack(fill=tk.X)
            ttk.Button(r3, text="Active Discharge: ON (2kΩ)",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:DISCH:1")).pack(side=tk.LEFT, padx=(0, 3))
            ttk.Button(r3, text="Active Discharge: OFF",
                       command=lambda c=ch: self.send_cmd(f"SET:LDSW{c}:DISCH:0")).pack(side=tk.LEFT, padx=(0, 14))

            tk.Label(r3, text="Hardware GPIO Switch:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
            cbo_gp = ttk.Combobox(r3, values=self.GPIO_PIN_CHOICES, width=15, state="readonly")
            cbo_gp.current(0); cbo_gp.pack(side=tk.LEFT, padx=4)
            inv_var = tk.BooleanVar(value=False)
            tk.Checkbutton(r3, text="Invert", variable=inv_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=3)
            ttk.Button(r3, text="Bind GPIO",
                       command=lambda c=ch, gp=cbo_gp, iv=inv_var:
                       self.send_cmd(f"SET:LDSW{c}:GPIO:{gp.current()}:{1 if iv.get() else 0}")).pack(side=tk.LEFT, padx=4)

            self.ldsw_widgets[ch] = {"lbl": lbl_st}
        return tab

    # --- TAB 4: GPIO & LEDS ---
    def _create_gpio_led_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner

        # LED Drivers
        c_led = self._card(p, "LED Drivers (LED0 / LED1 / LED2 — 5 mA Low-Side Sinks on P9 & P17)")
        self.led_mode_combos = []
        for idx, default_idx in [(0, 0), (1, 1), (2, 2)]:
            row = tk.Frame(c_led, bg=self.BG_CARD); row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=f"LED {idx}:", bg=self.BG_CARD, font=("Segoe UI", 9, "bold"), width=7, anchor="w").pack(side=tk.LEFT)
            cbo = ttk.Combobox(row, values=self.LED_MODES, width=18, state="readonly")
            cbo.current(default_idx); cbo.pack(side=tk.LEFT, padx=4)
            self.led_mode_combos.append(cbo)
            ttk.Button(row, text="Set Mode",
                       command=lambda i=idx, cb=cbo: self.send_cmd(f"SET:LED:{i}:MODE:{cb.current()}")).pack(side=tk.LEFT, padx=3)
            ttk.Button(row, text="💡 ON (Host)", style="Blue.TButton",
                       command=lambda i=idx: self.send_cmd(f"SET:LED:{i}:ON")).pack(side=tk.LEFT, padx=(10, 3))
            ttk.Button(row, text="OFF",
                       command=lambda i=idx: self.send_cmd(f"SET:LED:{i}:OFF")).pack(side=tk.LEFT, padx=3)

        r_led_all = tk.Frame(c_led, bg=self.BG_CARD); r_led_all.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(r_led_all, text="All LEDs ON", style="Primary.TButton",
                   command=lambda: [self.send_cmd(f"SET:LED:{i}:ON") for i in range(3)]).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_led_all, text="All LEDs OFF",
                   command=lambda: [self.send_cmd(f"SET:LED:{i}:OFF") for i in range(3)]).pack(side=tk.LEFT, padx=3)
        self.btn_rgb = ttk.Button(r_led_all, text="▶ Start LED Sequence Test", style="Success.TButton",
                                  command=self._toggle_rgb_demo)
        self.btn_rgb.pack(side=tk.LEFT, padx=10)

        # GPIO Configurator
        c_gpio = self._card(p, "GPIO 0 – 4 Full Hardware Configurator (Header P12 & Buttons SW2/SW3/SW4)")
        r_top = tk.Frame(c_gpio, bg=self.BG_CARD); r_top.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r_top, text="Select Pin:", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.cbo_gpio_pin = ttk.Combobox(r_top, values=["0 (SW2)", "1 (SW3)", "2 (SW4)", "3", "4"], width=9, state="readonly")
        self.cbo_gpio_pin.current(0); self.cbo_gpio_pin.pack(side=tk.LEFT, padx=5)

        tk.Label(r_top, text="Mode:", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(8, 3))
        self.cbo_gpio_mode = ttk.Combobox(r_top, values=self.GPIO_MODES, width=22, state="readonly")
        self.cbo_gpio_mode.current(0); self.cbo_gpio_mode.pack(side=tk.LEFT, padx=3)

        self.gpio_drive_var = tk.IntVar(value=0)
        self.gpio_pu_var = tk.BooleanVar(value=True)
        self.gpio_pd_var = tk.BooleanVar(value=False)
        self.gpio_od_var = tk.BooleanVar(value=False)
        self.gpio_deb_var = tk.BooleanVar(value=True)

        r_opts = tk.Frame(c_gpio, bg=self.BG_CARD); r_opts.pack(fill=tk.X, pady=(0, 6))
        tk.Checkbutton(r_opts, text="6mA Drive (off=1mA)", variable=self.gpio_drive_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_opts, text="Pull-Up", variable=self.gpio_pu_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_opts, text="Pull-Down", variable=self.gpio_pd_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_opts, text="Open-Drain", variable=self.gpio_od_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_opts, text="Debounce", variable=self.gpio_deb_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        ttk.Button(r_opts, text="Apply GPIO Config", style="Primary.TButton",
                   command=self._apply_gpio_cfg).pack(side=tk.LEFT, padx=10)

        r_quick = tk.Frame(c_gpio, bg=self.BG_CARD); r_quick.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r_quick, text="Quick Pin Actions:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(r_quick, text="Output HIGH (VDDIO)", style="Success.TButton",
                   command=lambda: self.send_cmd(f"SET:GPIO:{self.cbo_gpio_pin.current()}:OUT:HIGH")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_quick, text="Output LOW (GND)", style="Danger.TButton",
                   command=lambda: self.send_cmd(f"SET:GPIO:{self.cbo_gpio_pin.current()}:OUT:LOW")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_quick, text="Input + Pull-Up (Button)",
                   command=lambda: self.send_cmd(f"SET:GPIO:{self.cbo_gpio_pin.current()}:INPUT")).pack(side=tk.LEFT, padx=3)

        r_btn = tk.Frame(c_gpio, bg=self.BG_CARD); r_btn.pack(fill=tk.X)
        tk.Label(r_btn, text="Standalone EK Button Mode (SW2: BUCK1 V, SW3: LDSW1 ON/OFF, SW4: BUCK2 V):",
                 bg=self.BG_CARD, fg=self.COLOR_INDIGO, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(r_btn, text="Enable Button Control", style="Success.TButton",
                   command=lambda: self.send_cmd("SET:BTNCTRL:1")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_btn, text="Disable (Raw GPIO)",
                   command=lambda: self.send_cmd("SET:BTNCTRL:0")).pack(side=tk.LEFT, padx=3)

        return tab

    # --- TAB 5: POF, TIMER, WATCHDOG, SHIP & HIBERNATE ---
    def _create_sys_timer_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner

        # 1. Power-Fail Comparator (POF)
        c_pof = self._card(p, "Power-Fail Comparator (POF) — VSYS Early Warning")
        r_pof = tk.Frame(c_pof, bg=self.BG_CARD); r_pof.pack(fill=tk.X)
        self.pof_en_var = tk.BooleanVar(value=False)
        self.pof_hi_var = tk.BooleanVar(value=False)
        tk.Checkbutton(r_pof, text="Enable POF", variable=self.pof_en_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_pof, text="Active HIGH (off=Low)", variable=self.pof_hi_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Label(r_pof, text="VSYS Threshold:", bg=self.BG_CARD).pack(side=tk.LEFT, padx=(8, 4))
        self.cbo_pof_th = ttk.Combobox(r_pof, values=self.POF_THRESHOLDS, width=10, state="readonly")
        self.cbo_pof_th.current(0); self.cbo_pof_th.pack(side=tk.LEFT, padx=4)
        ttk.Button(r_pof, text="Apply POF", style="Primary.TButton",
                   command=lambda: self.send_cmd(
                       f"SET:POF:{1 if self.pof_en_var.get() else 0}:{1 if self.pof_hi_var.get() else 0}:{self.cbo_pof_th.current()}"
                   )).pack(side=tk.LEFT, padx=8)

        # 2. Timer & Watchdog
        c_tmr = self._card(p, "24-bit Timer, Watchdog & Boot Monitor")
        r_tmr = tk.Frame(c_tmr, bg=self.BG_CARD); r_tmr.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r_tmr, text="Mode:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        self.cbo_tmr_mode = ttk.Combobox(r_tmr, values=self.TIMER_MODES, width=20, state="readonly")
        self.cbo_tmr_mode.current(3); self.cbo_tmr_mode.pack(side=tk.LEFT, padx=4)
        tk.Label(r_tmr, text="Prescaler:", bg=self.BG_CARD).pack(side=tk.LEFT, padx=(6, 2))
        self.cbo_tmr_pre = ttk.Combobox(r_tmr, values=["0: 16 ms (Slow)", "1: 2 ms (Fast)"], width=15, state="readonly")
        self.cbo_tmr_pre.current(0); self.cbo_tmr_pre.pack(side=tk.LEFT, padx=4)
        tk.Label(r_tmr, text="Ticks:", bg=self.BG_CARD).pack(side=tk.LEFT, padx=(6, 2))
        self.ent_tmr_ticks = ttk.Entry(r_tmr, width=8); self.ent_tmr_ticks.insert(0, "250")
        self.ent_tmr_ticks.pack(side=tk.LEFT, padx=4)

        r_tmr2 = tk.Frame(c_tmr, bg=self.BG_CARD); r_tmr2.pack(fill=tk.X)
        ttk.Button(r_tmr2, text="Load Target", style="Primary.TButton",
                   command=lambda: self.send_cmd(
                       f"SET:TIMER:CFG:{self.cbo_tmr_mode.current()}:{self.cbo_tmr_pre.current()}:{self.ent_tmr_ticks.get()}"
                   )).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_tmr2, text="Start Timer", style="Success.TButton",
                   command=lambda: self.send_cmd("SET:TIMER:START")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_tmr2, text="Stop Timer", style="Danger.TButton",
                   command=lambda: self.send_cmd("SET:TIMER:STOP")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_tmr2, text="Kick Watchdog", style="Amber.TButton",
                   command=lambda: self.send_cmd("SET:TIMER:KICK")).pack(side=tk.LEFT, padx=3)
        ttk.Button(r_tmr2, text="BootMon ON", command=lambda: self.send_cmd("SET:BOOTMON:1")).pack(side=tk.LEFT, padx=(10, 2))
        ttk.Button(r_tmr2, text="BootMon OFF", command=lambda: self.send_cmd("SET:BOOTMON:0")).pack(side=tk.LEFT, padx=2)

        # 3. SHPHLD, Ship Mode, Hibernate & Reset
        c_shp = self._card(p, "SHPHLD Button, Ship Mode (370 nA), Hibernate & System Reset")
        r_shp1 = tk.Frame(c_shp, bg=self.BG_CARD); r_shp1.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r_shp1, text="SHPHLD Debounce:", bg=self.BG_CARD).pack(side=tk.LEFT)
        self.cbo_shp_deb = ttk.Combobox(r_shp1, values=self.SHPHLD_DEBOUNCE, width=16, state="readonly")
        self.cbo_shp_deb.current(3); self.cbo_shp_deb.pack(side=tk.LEFT, padx=4)
        self.lp_dis_var = tk.BooleanVar(value=False)
        self.lp_two_var = tk.BooleanVar(value=False)
        tk.Checkbutton(r_shp1, text="Disable Long-Press Reset", variable=self.lp_dis_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r_shp1, text="2-Button Reset (SHPHLD+GPIO0)", variable=self.lp_two_var, bg=self.BG_CARD).pack(side=tk.LEFT, padx=4)
        ttk.Button(r_shp1, text="Apply SHPHLD",
                   command=lambda: self.send_cmd(
                       f"SET:SHPHLD:{self.cbo_shp_deb.current()}:{1 if self.lp_dis_var.get() else 0}:{1 if self.lp_two_var.get() else 0}"
                   )).pack(side=tk.LEFT, padx=6)

        r_shp2 = tk.Frame(c_shp, bg=self.BG_CARD); r_shp2.pack(fill=tk.X)
        tk.Label(r_shp2, text="Hibernate Wake (sec):", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        self.ent_hib_sec = ttk.Entry(r_shp2, width=6); self.ent_hib_sec.insert(0, "10")
        self.ent_hib_sec.pack(side=tk.LEFT, padx=4)
        ttk.Button(r_shp2, text="🌙 Enter Hibernate", style="Amber.TButton",
                   command=self.confirm_hibernate).pack(side=tk.LEFT, padx=4)
        ttk.Button(r_shp2, text="⚡ Enter Ship Mode (370nA)", style="Danger.TButton",
                   command=self.confirm_ship_mode).pack(side=tk.LEFT, padx=6)
        ttk.Button(r_shp2, text="🔄 Full SW Power-Cycle", style="Danger.TButton",
                   command=self.confirm_sw_reset).pack(side=tk.LEFT, padx=6)
        ttk.Button(r_shp2, text="Clear Reset/Error Log",
                   command=lambda: self.send_cmd("SET:ERR:CLEAR")).pack(side=tk.LEFT, padx=6)
        return tab

    # --- TAB 6: REGISTER LAB & EK WIRING GUIDE ---
    def _create_reg_lab_tab(self):
        tab = ScrollableTab(self.tab_container, self.BG_APP)
        p = tab.inner

        c_reg = self._card(p, "Raw I2C Register Inspector (Read / Write ANY nPM1300 16-bit Register)")
        r_reg = tk.Frame(c_reg, bg=self.BG_CARD); r_reg.pack(fill=tk.X, pady=(0, 6))
        tk.Label(r_reg, text="Reg Addr (Hex):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.ent_reg_addr = ttk.Entry(r_reg, width=8); self.ent_reg_addr.insert(0, "0804")
        self.ent_reg_addr.pack(side=tk.LEFT, padx=4)
        ttk.Button(r_reg, text="READ Reg", style="Primary.TButton",
                   command=lambda: self.send_cmd(f"REG:READ:{self.ent_reg_addr.get().strip()}")).pack(side=tk.LEFT, padx=4)

        tk.Label(r_reg, text="Value (Hex):", bg=self.BG_CARD, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(12, 2))
        self.ent_reg_val = ttk.Entry(r_reg, width=6); self.ent_reg_val.insert(0, "01")
        self.ent_reg_val.pack(side=tk.LEFT, padx=4)
        ttk.Button(r_reg, text="WRITE Reg", style="Danger.TButton",
                   command=lambda: self.send_cmd(f"REG:WRITE:{self.ent_reg_addr.get().strip()}:{self.ent_reg_val.get().strip()}")).pack(side=tk.LEFT, padx=4)

        r_pre = tk.Frame(c_reg, bg=self.BG_CARD); r_pre.pack(fill=tk.X)
        tk.Label(r_pre, text="Quick Peek:", bg=self.BG_CARD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        for label, addr in [
            ("VBUSSTAT (0207)", "0207"), ("CHGSTAT (0334)", "0334"),
            ("BUCKSTAT (0434)", "0434"), ("GPIOSTAT (061E)", "061E"),
            ("LDSWSTAT (0804)", "0804"), ("LDSWCFG (0807)", "0807"),
            ("POFCFG (0900)", "0900"), ("RSTCAUSE (0E03)", "0E03"),
        ]:
            ttk.Button(r_pre, text=label,
                       command=lambda a=addr: (self.ent_reg_addr.delete(0, tk.END),
                                               self.ent_reg_addr.insert(0, a),
                                               self.send_cmd(f"REG:READ:{a}"))).pack(side=tk.LEFT, padx=2)

        c_wire = self._card(p, "nPM1300-EK Physical Connections & Main Circuit Supply Guide")
        guide_txt = (
            "1. ESP32 <-> nPM1300-EK (I2C / TWI on Header P11):\n"
            "   • ESP32 GPIO 21 (SDA) -> P11 Pin 1 (SDA)  |  ESP32 GPIO 22 (SCL) -> P11 Pin 2 (SCL)\n"
            "   • ESP32 GND -> P11 Pin 4 (GND)  |  Keep P18 jumper on VDDIO <-> VOUT2 (3.0V) OR connect ESP32 3.3V to P11 Pin 3 (VDDIO) with P18 removed.\n"
            "   • IMPORTANT: Unplug USB from J4 (nPM CONTROLLER) when using ESP32 on P11 so the onboard nRF5340 doesn't contend on I2C!\n\n"
            "2. Power Input & Battery (USB J3 / P2 & Battery J1/J2/P1):\n"
            "   • USB-C Power -> J3 (USB PMIC) [4.0V–5.5V].\n"
            "   • Li-Ion/LiPo Battery -> J1 (2-pin JST, Pin 1 = GND!) or P1 Pin 3 (VBAT) & Pin 5 (GND), with jumper on P1 Pin 1-2 (VBATIN <-> VBAT).\n\n"
            "3. Main Circuit Supply ON/OFF WITHOUT External MOSFET/Relay:\n"
            "   • Option A (Recommended <=100mA Load Switch or <=50mA LDO): Use P8 (LS/LDO)!\n"
            "     - On P15: Keep jumper on Pin 1-2 (VOUT1->LSIN1) or Pin 3-4 (VOUT2->LSIN2), OR wire VSYS probe loop directly to P8 IN1/IN2.\n"
            "     - On P15: REMOVE jumpers on Pin 5-6 & Pin 7-8 (disconnects onboard dummy loads R8/R7).\n"
            "     - Connect Your Main Circuit (+) to P8 Pin 3 (OUT1) or Pin 4 (OUT2), and GND to P4/P5/P11 GND.\n"
            "     - Use the top 'MAIN CIRCUIT SUPPLY SWITCH' -> LDSW1/LDSW2 -> POWER ON / OFF / CYCLE!\n"
            "   • Option B (Up to 200mA Regulated 1.0–3.3V): Connect Main Circuit (+) to P4 Pin 1/2 (VOUT1) & GND to P4 Pin 3/4, control via BUCK1!\n"
            "   • Option C (Whole-Board Cutoff up to 1A/1.5A on VSYS): Connect Main Circuit to VSYS & GND; Ship Mode cuts battery power to 370 nA (wake via SW1 button)."
        )
        tk.Label(c_wire, text=guide_txt, bg=self.BG_CARD, fg=self.TEXT_MAIN,
                 font=("Consolas", 8), justify="left").pack(anchor="w")
        return tab

    # =========================================================================
    # DIAGNOSTIC CONSOLE
    # =========================================================================

    def _build_diagnostic_console(self):
        box = tk.Frame(self, bg=self.BG_CARD, highlightbackground=self.BORDER_COLOR,
                       highlightthickness=1, padx=14, pady=6)
        box.pack(fill=tk.X, padx=18, pady=(0, 10))
        bar = tk.Frame(box, bg=self.BG_CARD); bar.pack(fill=tk.X, pady=(0, 4))
        tk.Label(bar, text="SERIAL MONITOR & COMMAND LOG", bg=self.BG_CARD,
                 fg=self.COLOR_INDIGO, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        ttk.Button(bar, text="Clear", command=lambda: self.txt_console.delete("1.0", tk.END)).pack(side=tk.RIGHT)

        self.txt_console = tk.Text(box, bg="#0f172a", fg="#f8fafc", insertbackground="#ffffff",
                                   font=("Consolas", 8), height=5, relief="flat", bd=0)
        self.txt_console.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        for tag, col in [("TX", "#818cf8"), ("RX", "#34d399"), ("INFO", "#a78bfa"), ("ERROR", "#f87171")]:
            self.txt_console.tag_config(tag, foreground=col, font=("Consolas", 8, "bold"))
        sb = ttk.Scrollbar(box, orient=tk.VERTICAL, command=self.txt_console.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_console.config(yscrollcommand=sb.set)

    # =========================================================================
    # SERIAL CONNECTION & ACTIONS
    # =========================================================================

    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_combo["values"] = ports
        if ports:
            self.port_combo.current(0)
        else:
            self.port_combo.set("No COM Ports")

    def toggle_connection(self):
        if self.ser and self.ser.is_open:
            self.disconnect_serial()
        else:
            self.connect_serial()

    def connect_serial(self):
        port = self.port_combo.get()
        if not port or port == "No COM Ports":
            messagebox.showerror("Connection Error", "Please select a valid COM Port!")
            return
        try:
            self.ser = serial.Serial(port, 115200, timeout=1)
            self.running = True
            self.btn_connect.config(text="Disconnect", style="Danger.TButton")
            self.lbl_conn_status.config(text="● ONLINE", bg=self.COLOR_EMERALD_BG, fg=self.COLOR_EMERALD)
            self.log(f"[INFO] Connected to {port} @ 115200 baud.", tag="INFO")
            self.read_thread = threading.Thread(target=self._read_serial_loop, daemon=True)
            self.read_thread.start()
            self.after(400, lambda: self.send_cmd("GET:STATUS"))
        except Exception as e:
            messagebox.showerror("Serial Error", f"Failed to open {port}:\n{e}")

    def disconnect_serial(self):
        self.running = False
        self.rgb_demo_running = False
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
        self.btn_connect.config(text="Connect", style="Primary.TButton")
        self.lbl_conn_status.config(text="● DISCONNECTED", bg=self.BG_APP, fg=self.TEXT_MUTED)
        self.lbl_mode.config(text="OFF / DISCONNECTED", bg=self.BG_APP, fg=self.TEXT_MUTED)
        self.ring_gauge.set_value(0)
        self.log("[INFO] Disconnected.", tag="INFO")

    def send_cmd(self, cmd_str):
        if not self.ser or not self.ser.is_open:
            messagebox.showwarning("Not Connected", "Connect to ESP32 Serial port first!")
            return
        try:
            self.ser.write((cmd_str + "\n").encode("utf-8"))
            self.log(f">> TX: {cmd_str}", tag="TX")
        except Exception as e:
            self.log(f"[ERROR] Send failed: {e}", tag="ERROR")

    def _preset_ichg(self, ma):
        self.cbo_ichg.set(ma)
        self.apply_charge_current()

    def _preset_vterm(self, mv):
        self.cbo_vterm.set(mv)
        self.apply_termination_voltage()

    def apply_vbus_limit(self):
        ma = self.cbo_vbus_ilim.get()
        if ma.isdigit():
            self.send_cmd(f"SET:VBUS:ILIM:{ma}")

    def apply_charge_current(self):
        ma = self.cbo_ichg.get()
        if ma.isdigit():
            self.send_cmd(f"SET:CHG:CURRENT:{ma}")

    def apply_termination_voltage(self):
        mv = self.cbo_vterm.get()
        if mv.isdigit():
            self.send_cmd(f"SET:CHG:VTERM:{mv}")

    def _apply_gpio_cfg(self):
        pin = self.cbo_gpio_pin.current()
        mode = self.cbo_gpio_mode.current()
        drv = 1 if self.gpio_drive_var.get() else 0
        pu = 1 if self.gpio_pu_var.get() else 0
        pd = 1 if self.gpio_pd_var.get() else 0
        od = 1 if self.gpio_od_var.get() else 0
        deb = 1 if self.gpio_deb_var.get() else 0
        self.send_cmd(f"SET:GPIO:{pin}:CFG:{mode}:{drv}:{pu}:{pd}:{od}:{deb}")

    def _toggle_rgb_demo(self):
        if not self.ser or not self.ser.is_open:
            messagebox.showwarning("Not Connected", "Connect to ESP32 first!")
            return
        self.rgb_demo_running = not self.rgb_demo_running
        self.btn_rgb.config(text="⏹ Stop Sequence" if self.rgb_demo_running else "▶ Start LED Sequence Test")
        if self.rgb_demo_running:
            self.rgb_step = 0
            self._run_rgb_step()

    def _run_rgb_step(self):
        if not self.rgb_demo_running or not self.ser or not self.ser.is_open:
            return
        active = self.rgb_step % 3
        for i in range(3):
            self.send_cmd(f"SET:LED:{i}:{'ON' if i == active else 'OFF'}")
        self.rgb_step += 1
        self.after(600, self._run_rgb_step)

    def confirm_ship_mode(self):
        if messagebox.askyesno("Confirm Ship Mode",
                               "Enter Ship Mode (370 nA)? All outputs turn OFF until SHPHLD button (SW1) is pressed or USB VBUS is plugged in."):
            self.send_cmd("SET:SHIPMODE")

    def confirm_hibernate(self):
        sec = self.ent_hib_sec.get().strip()
        if not sec.isdigit() or int(sec) < 1:
            messagebox.showerror("Invalid Time", "Enter wake-up seconds >= 1.")
            return
        if messagebox.askyesno("Confirm Hibernate",
                               f"Enter Hibernate Mode and wake up automatically after {sec} seconds (requires VBUS unplugged)?"):
            self.send_cmd(f"SET:HIBERNATE:{sec}")

    def confirm_sw_reset(self):
        if messagebox.askyesno("Confirm Power-Cycle", "Perform full nPM1300 software reset (power cycles all rails for 100 ms)?"):
            self.send_cmd("SET:SWRESET")

    def _read_serial_loop(self):
        while self.running and self.ser and self.ser.is_open:
            try:
                line = self.ser.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue
                if line.startswith("{") and line.endswith("}"):
                    self.after(0, self._update_telemetry, line)
                else:
                    self.after(0, lambda l=line: self.log(f"<< RX: {l}", tag="RX"))
            except Exception:
                break

    def _set_pill(self, name, text, active):
        bg = self.COLOR_EMERALD_BG if active else "#f1f5f9"
        fg = self.COLOR_EMERALD if active else self.TEXT_MUTED
        self.rail_pills[name].config(text=text, bg=bg, fg=fg)

    def _update_telemetry(self, json_str):
        try:
            d = json.loads(json_str)
            if "error" in d:
                self.log(f"[PMIC ERROR] {d['error']}", tag="ERROR")
                return
            if d.get("sleep") == 1:
                self.lbl_mode.config(text=f"🌙 {d.get('mode', 'SHIP / ASLEEP')}",
                                     bg=self.COLOR_AMBER_BG, fg=self.COLOR_AMBER)
                self.lbl_vbat.config(text="ASLEEP (0V)", fg=self.COLOR_AMBER)
                self.lbl_ibat.config(text="0.00 mA", fg=self.TEXT_MUTED)
                self.lbl_ibat_sub.config(text="State: PMIC in Ship Mode", fg=self.COLOR_AMBER)
                self.ring_gauge.set_value(0)
                for r in ["BUCK1", "BUCK2", "LDSW1", "LDSW2", "SHPHLD"]:
                    self._set_pill(r, f"{r}: OFF", False)
                return

            vbat = d.get("vbat", 0.0)
            ibat = d.get("ibat", 0.0)
            vbus = d.get("vbus", 0.0)
            ibus = d.get("ibus", 0.0)
            vsys = d.get("vsys", 0.0)
            dietemp = d.get("dietemp", 0.0)
            ntc = d.get("ntc", 0)
            vterm_mv = d.get("vterm", 4200)
            mode = d.get("mode", "UNKNOWN")

            # Sparkline & Hero Cards
            if vbat > 0:
                self.sparkline.add_data(vbat, ibat)

            self.lbl_vbat.config(text=f"{vbat:.3f} V", fg=self.COLOR_INDIGO)
            vterm_v = vterm_mv / 1000.0
            pct = max(0, min(100, int(((vbat - 3.0) / max(0.3, vterm_v - 3.0)) * 100)))
            self.ring_gauge.set_value(pct)
            self.lbl_vbat_sub.config(text=f"VTERM: {vterm_v:.2f}V ({pct}%) | ICHG: {d.get('ichg', 200)}mA")
            self.lbl_vsys_temp.config(text=f"VSYS: {vsys:.2f}V | Die: {dietemp:.1f}°C")

            pwr_mw = abs(vbat * ibat)
            self.lbl_pwr.config(text=f"Power: {pwr_mw:.1f} mW | NTC ADC: {ntc}")
            if ibat > 1.0:
                self.lbl_ibat.config(text=f"+{ibat:.2f} mA", fg=self.COLOR_EMERALD)
                self.lbl_ibat_sub.config(text="State: ⬆ Charging", fg=self.COLOR_EMERALD)
            elif ibat < -1.0:
                self.lbl_ibat.config(text=f"{ibat:.2f} mA", fg=self.COLOR_ROSE)
                self.lbl_ibat_sub.config(text="State: ⬇ Discharging", fg=self.COLOR_ROSE)
            else:
                self.lbl_ibat.config(text=f"{ibat:.2f} mA", fg=self.COLOR_INDIGO)
                self.lbl_ibat_sub.config(text="State: Idle / Standby", fg=self.TEXT_MUTED)

            usbc = d.get("usbc", 0)
            cc_map = {0: "None", 1: "Def", 2: "1.5A", 3: "3.0A"}
            cc_str = f"CC1:{cc_map.get(usbc & 0x03, '?')}/CC2:{cc_map.get((usbc >> 2) & 0x03, '?')}"
            self.lbl_vbus.config(text=f"VBUS: {vbus:.2f}V ({ibus:.0f}mA) | {cc_str}")

            if "CHARGING" in mode:
                self.lbl_mode.config(text=f"⚡ {mode}", bg=self.COLOR_EMERALD_BG, fg=self.COLOR_EMERALD)
            elif "DISCHARGING" in mode:
                self.lbl_mode.config(text=f"🔋 {mode}", bg=self.COLOR_ROSE_BG, fg=self.COLOR_ROSE)
            elif "FULL" in mode:
                self.lbl_mode.config(text=f"✓ {mode}", bg=self.COLOR_INDIGO_BG, fg=self.COLOR_INDIGO)
            elif "FAULT" in mode:
                self.lbl_mode.config(text=f"⚠ {mode}", bg=self.COLOR_AMBER_BG, fg=self.COLOR_AMBER)
            else:
                self.lbl_mode.config(text=mode, bg=self.BG_APP, fg=self.TEXT_MUTED)

            err = d.get("err", 0)
            rst = d.get("rst", 0)
            self.lbl_err.config(
                text=f"Err: 0x{err:02X} | RstCause: 0x{rst:02X} | POF: 0x{d.get('pof', 0):02X}",
                fg=self.COLOR_ROSE if err else self.COLOR_EMERALD
            )

            # Rail Status Pills & Buck/LDSW Tab Labels
            bstat = d.get("buck_stat", 0)
            b1_on = bool(bstat & 0x04)
            b2_on = bool(bstat & 0x40)
            b_modes = {0: "AUTO", 1: "PFM", 2: "PWM", 3: "PWM"}
            b1_m = b_modes.get(bstat & 0x03, "?")
            b2_m = b_modes.get((bstat >> 4) & 0x03, "?")
            b1_mv, b2_mv = d.get("b1_mv", 1800), d.get("b2_mv", 3000)

            self._set_pill("BUCK1", f"BUCK1: {'ON ' + str(b1_mv/1000) + 'V' if b1_on else 'OFF'}", b1_on)
            self._set_pill("BUCK2", f"BUCK2: {'ON ' + str(b2_mv/1000) + 'V' if b2_on else 'OFF'}", b2_on)
            self.buck_widgets[1]["lbl"].config(text=f"{'ON' if b1_on else 'OFF'} | {b1_mv} mV | Mode: {b1_m}")
            self.buck_widgets[2]["lbl"].config(text=f"{'ON' if b2_on else 'OFF'} | {b2_mv} mV | Mode: {b2_m}")

            ldstat = d.get("ldsw_stat", 0)
            ld1_is_ldo = bool(d.get("ld1_ldo", 0))
            ld2_is_ldo = bool(d.get("ld2_ldo", 0))
            l1_on = bool(ldstat & 0x03)
            l2_on = bool(ldstat & 0x0C)
            l1_mv, l2_mv = d.get("l1_mv", 1800), d.get("l2_mv", 3300)

            l1_tag = f"LDO {l1_mv/1000:.1f}V" if ld1_is_ldo else "LS"
            l2_tag = f"LDO {l2_mv/1000:.1f}V" if ld2_is_ldo else "LS"
            self._set_pill("LDSW1", f"CH1({l1_tag}): {'ON' if l1_on else 'OFF'}", l1_on)
            self._set_pill("LDSW2", f"CH2({l2_tag}): {'ON' if l2_on else 'OFF'}", l2_on)
            self.ldsw_widgets[1]["lbl"].config(
                text=f"{'ON' if l1_on else 'OFF'} | Type: {'LDO (' + str(l1_mv) + 'mV)' if ld1_is_ldo else 'Load Switch'}"
            )
            self.ldsw_widgets[2]["lbl"].config(
                text=f"{'ON' if l2_on else 'OFF'} | Type: {'LDO (' + str(l2_mv) + 'mV)' if ld2_is_ldo else 'Load Switch'}"
            )

            shphld = d.get("shphld", 1)
            self._set_pill("SHPHLD", f"SHPHLD: {'LOW' if shphld == 0 else 'HIGH'}", shphld == 0)

            # GPIO Monitor
            gpio_val = d.get("gpio", 0x1F)
            names = ["SW2 (GPIO 0)", "SW3 (GPIO 1)", "SW4 (GPIO 2)", "GPIO 3", "GPIO 4"]
            for i in range(5):
                val = (gpio_val >> i) & 0x01
                if val == 0:
                    self.lbl_gpios[i].config(text=f"⚡ {names[i]}: LOW (0)",
                                             bg=self.COLOR_EMERALD_BG, fg=self.COLOR_EMERALD)
                else:
                    self.lbl_gpios[i].config(text=f"● {names[i]}: HIGH (1)",
                                             bg="#f1f5f9", fg=self.TEXT_MUTED)
        except Exception:
            pass

    def log(self, text, tag=None):
        if tag:
            self.txt_console.insert(tk.END, text + "\n", tag)
        else:
            self.txt_console.insert(tk.END, text + "\n")
        self.txt_console.see(tk.END)


if __name__ == "__main__":
    app = NPM1300GUI()
    app.mainloop()
