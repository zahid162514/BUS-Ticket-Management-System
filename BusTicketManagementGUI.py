import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from BusTicketManagement import BusReservationSystem
from bus import COLS, ROWS

BG = "#0b1220"
PANEL = "#111827"
CARD = "#1f2937"
CARD_ALT = "#172033"
TEXT = "#e5e7eb"
MUTED = "#94a3b8"
BORDER = "#334155"
ACCENT = "#38bdf8"
ACCENT_HOVER = "#0ea5e9"
SUCCESS = "#22c55e"
SUCCESS_DARK = "#14532d"
DANGER = "#ef4444"
DANGER_DARK = "#7f1d1d"
SELECTED = "#2563eb"

FONT = "Segoe UI"
SEAT_COLUMN_POSITIONS = {0: 1, 1: 2, 2: 4, 3: 5}


class BusReservationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.system = BusReservationSystem()
        self.title("Bus Ticket Management")
        self.geometry("1360x900")
        self.minsize(1180, 800)
        self.configure(bg=BG)

        self.selected_destination = tk.StringVar()
        self.selected_row = tk.IntVar(value=-1)
        self.selected_col = tk.IntVar(value=-1)
        self.selected_seat_label = tk.StringVar(value="No seat selected")
        self.passenger_name = tk.StringVar()
        self.passenger_phone = tk.StringVar()
        self.status_text = tk.StringVar(value="Ready")

        self.metric_total_buses = tk.StringVar(value="0")
        self.metric_booked_seats = tk.StringVar(value="0")
        self.metric_available_seats = tk.StringVar(value="0")
        self.metric_active_bookings = tk.StringVar(value="0")

        self.current_bus_id_var = tk.StringVar(value="--")
        self.current_route_var = tk.StringVar(value="--")
        self.current_schedule_var = tk.StringVar(value="--")
        self.current_fare_var = tk.StringVar(value="--")
        self.current_availability_var = tk.StringVar(value="--")

        self.seat_buttons = {}
        self.bus_tree = None
        self.booking_tree = None
        self.destination_combo = None
        self.log_text = None
        self.startup_message = "Ready"

        self._build_styles()
        self._build_layout()
        self._load_saved_data_on_startup()
        self.refresh_all()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._set_status(self.startup_message)
        self._append_log(self.startup_message)

    def _build_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".", background=BG, foreground=TEXT, font=(FONT, 10))
        style.configure("App.TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Card.TFrame", background=CARD)
        style.configure("CardTitle.TLabel", background=CARD, foreground=MUTED, font=(FONT, 10, "bold"))
        style.configure("CardValue.TLabel", background=CARD, foreground=TEXT, font=(FONT, 20, "bold"))
        style.configure("Accent.TButton", background=ACCENT, foreground="#08111f", font=(FONT, 10, "bold"), padding=(12, 8), borderwidth=0)
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER)], foreground=[("active", "#ffffff")])
        style.configure("Ghost.TButton", background=CARD, foreground=TEXT, font=(FONT, 10, "bold"), padding=(12, 8), borderwidth=0)
        style.map("Ghost.TButton", background=[("active", CARD_ALT)])
        style.configure("Danger.TButton", background=DANGER, foreground="#ffffff", font=(FONT, 10, "bold"), padding=(12, 8), borderwidth=0)
        style.map("Danger.TButton", background=[("active", DANGER_DARK)], foreground=[("active", "#ffffff")])
        style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background=CARD_ALT, foreground=TEXT, font=(FONT, 10, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#ffffff")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 8), font=(FONT, 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])
        style.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXT, arrowcolor=TEXT)

    def _build_layout(self):
        header = tk.Frame(self, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        header.pack(fill="x", padx=18, pady=(18, 12))
        header.columnconfigure(0, weight=1)
        header.columnconfigure(1, weight=0)

        left_header = tk.Frame(header, bg=PANEL)
        left_header.grid(row=0, column=0, sticky="w", padx=18, pady=16)
        tk.Label(
            left_header,
            text="Bus Ticket Management",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 24, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left_header,
            text="Book seats, manage cancellations, and keep the route board clean.",
            bg=PANEL,
            fg=MUTED,
            font=(FONT, 10),
        ).pack(anchor="w", pady=(4, 0))

        right_header = tk.Frame(header, bg=PANEL)
        right_header.grid(row=0, column=1, sticky="e", padx=18, pady=16)
        tk.Label(
            right_header,
            text="Live status",
            bg=PANEL,
            fg=MUTED,
            font=(FONT, 9, "bold"),
        ).pack(anchor="e")
        tk.Label(
            right_header,
            textvariable=self.status_text,
            bg=PANEL,
            fg=ACCENT,
            font=(FONT, 11, "bold"),
            justify="right",
            wraplength=260,
        ).pack(anchor="e", pady=(4, 0))

        metrics_frame = tk.Frame(self, bg=BG)
        metrics_frame.pack(fill="x", padx=18, pady=(0, 12))
        metric_specs = [
            ("Routes", self.metric_total_buses, ACCENT),
            ("Booked Seats", self.metric_booked_seats, DANGER),
            ("Available Seats", self.metric_available_seats, SUCCESS),
            ("Active Bookings", self.metric_active_bookings, "#f59e0b"),
        ]
        for index, (title, value_var, accent) in enumerate(metric_specs):
            metrics_frame.columnconfigure(index, weight=1)
            card = self._create_metric_card(metrics_frame, title, value_var, accent)
            card.grid(row=0, column=index, sticky="nsew", padx=6)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        self.overview_tab = tk.Frame(self.notebook, bg=BG)
        self.booking_tab = tk.Frame(self.notebook, bg=BG)
        self.manage_tab = tk.Frame(self.notebook, bg=BG)

        self.notebook.add(self.overview_tab, text="Dashboard")
        self.notebook.add(self.booking_tab, text="Book Ticket")
        self.notebook.add(self.manage_tab, text="Manage Bookings")

        self._build_overview_tab(self.overview_tab)
        self._build_booking_tab(self.booking_tab)
        self._build_manage_tab(self.manage_tab)

        status_bar = tk.Frame(self, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        status_bar.pack(fill="x", side="bottom")
        tk.Label(
            status_bar,
            text="Use the tabs to review buses, reserve seats, and manage existing bookings.",
            bg=PANEL,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w",
            padx=16,
            pady=8,
        ).pack(fill="x")

    def _create_metric_card(self, parent, title, value_var, accent):
        frame = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        tk.Frame(frame, bg=accent, height=4).pack(fill="x")
        body = tk.Frame(frame, bg=CARD)
        body.pack(fill="both", expand=True, padx=16, pady=14)
        tk.Label(body, text=title, bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(body, textvariable=value_var, bg=CARD, fg=accent, font=(FONT, 21, "bold")).pack(anchor="w", pady=(4, 0))
        return frame

    def _section_card(self, parent, title, subtitle=None):
        frame = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        header = tk.Frame(frame, bg=CARD)
        header.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(header, text=title, bg=CARD, fg=TEXT, font=(FONT, 14, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(
                header,
                text=subtitle,
                bg=CARD,
                fg=MUTED,
                font=(FONT, 9),
                wraplength=600,
                justify="left",
            ).pack(anchor="w", pady=(4, 0))
        content = tk.Frame(frame, bg=CARD)
        content.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        return frame, content

    def _detail_row(self, parent, label_text, value_var):
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=4)
        tk.Label(row, text=label_text, bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(side="left")
        tk.Label(row, textvariable=value_var, bg=CARD, fg=TEXT, font=(FONT, 10)).pack(side="right")

    def _build_overview_tab(self, parent):
        parent.columnconfigure(0, weight=3)
        parent.columnconfigure(1, weight=2)
        parent.rowconfigure(0, weight=1)

        left = tk.Frame(parent, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 0))
        right = tk.Frame(parent, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=(0, 0))
        left.rowconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        bus_card, bus_content = self._section_card(
            left,
            "Fleet Snapshot",
            "Compare routes, schedules, fares, and remaining seats at a glance.",
        )
        bus_card.pack(fill="both", expand=True)

        tree_container = tk.Frame(bus_content, bg=CARD)
        tree_container.pack(fill="both", expand=True)
        columns = ("bus_id", "source", "destination", "departure", "arrival", "fare", "available")
        self.bus_tree = ttk.Treeview(tree_container, columns=columns, show="headings", selectmode="browse")
        tree_columns = [
            ("bus_id", "Bus ID", 90),
            ("source", "Source", 120),
            ("destination", "Destination", 130),
            ("departure", "Departure", 110),
            ("arrival", "Arrival", 110),
            ("fare", "Fare", 90),
            ("available", "Open Seats", 95),
        ]
        for key, heading, width in tree_columns:
            self.bus_tree.heading(key, text=heading)
            self.bus_tree.column(key, width=width, anchor="center", stretch=True)
        self.bus_tree.bind("<<TreeviewSelect>>", self._on_bus_tree_select)
        bus_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.bus_tree.yview)
        self.bus_tree.configure(yscrollcommand=bus_scroll.set)
        self.bus_tree.pack(side="left", fill="both", expand=True)
        bus_scroll.pack(side="right", fill="y")

        button_row = tk.Frame(bus_content, bg=CARD)
        button_row.pack(fill="x", pady=(14, 0))
        ttk.Button(button_row, text="Use Selected Route", style="Accent.TButton", command=self._use_selected_overview_route).pack(side="left")
        ttk.Button(button_row, text="Refresh Board", style="Ghost.TButton", command=self.refresh_all).pack(side="left", padx=(10, 0))

        detail_card, detail_content = self._section_card(
            right,
            "Selected Route",
            "The booking tab follows this route automatically.",
        )
        detail_card.pack(fill="both", expand=True)
        tk.Label(detail_content, textvariable=self.current_bus_id_var, bg=CARD, fg=TEXT, font=(FONT, 24, "bold")).pack(anchor="w")
        tk.Label(detail_content, textvariable=self.current_route_var, bg=CARD, fg=ACCENT, font=(FONT, 11, "bold")).pack(anchor="w", pady=(4, 12))
        self._detail_row(detail_content, "Schedule", self.current_schedule_var)
        self._detail_row(detail_content, "Fare", self.current_fare_var)
        self._detail_row(detail_content, "Availability", self.current_availability_var)

        route_hint = tk.Frame(detail_content, bg=CARD_ALT, highlightthickness=1, highlightbackground=BORDER)
        route_hint.pack(fill="x", pady=(16, 0))
        tk.Label(
            route_hint,
            text="Select a bus in the table, then jump to booking with a single click.",
            bg=CARD_ALT,
            fg=TEXT,
            font=(FONT, 9),
            wraplength=300,
            justify="left",
            padx=14,
            pady=12,
        ).pack(fill="x")

    def _build_booking_tab(self, parent):
        parent.columnconfigure(0, weight=1, minsize=360)
        parent.columnconfigure(1, weight=2)
        parent.rowconfigure(0, weight=1)

        form_outer = tk.Frame(parent, bg=BG)
        form_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        seat_outer = tk.Frame(parent, bg=BG)
        seat_outer.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        form_card, form_content = self._section_card(
            form_outer,
            "Passenger Details",
            "Choose a destination, then click an open seat to reserve it.",
        )
        form_card.pack(fill="both", expand=True)

        tk.Label(form_content, text="Destination", bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(anchor="w")
        self.destination_combo = ttk.Combobox(form_content, textvariable=self.selected_destination, state="readonly")
        self.destination_combo.pack(fill="x", pady=(6, 14))
        self.destination_combo.bind("<<ComboboxSelected>>", self._on_destination_selected)

        tk.Label(form_content, text="Passenger Name", bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(anchor="w")
        name_entry = tk.Entry(
            form_content,
            textvariable=self.passenger_name,
            bg=CARD_ALT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            font=(FONT, 10),
        )
        name_entry.pack(fill="x", pady=(6, 14), ipady=8)

        tk.Label(form_content, text="Phone Number", bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(anchor="w")
        phone_entry = tk.Entry(
            form_content,
            textvariable=self.passenger_phone,
            bg=CARD_ALT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            font=(FONT, 10),
        )
        phone_entry.pack(fill="x", pady=(6, 14), ipady=8)

        tk.Label(form_content, text="Selected Seat", bg=CARD, fg=MUTED, font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(form_content, textvariable=self.selected_seat_label, bg=CARD, fg=TEXT, font=(FONT, 12, "bold")).pack(anchor="w", pady=(6, 14))

        info_card = tk.Frame(form_content, bg=CARD_ALT, highlightthickness=1, highlightbackground=BORDER)
        info_card.pack(fill="x", pady=(0, 14))
        tk.Label(info_card, text="Route Details", bg=CARD_ALT, fg=TEXT, font=(FONT, 10, "bold"), padx=14, pady=10).pack(anchor="w")
        info_body = tk.Frame(info_card, bg=CARD_ALT, padx=14, pady=0)
        info_body.pack(fill="x", padx=0, pady=(0, 10))
        self._detail_row(info_body, "Bus ID", self.current_bus_id_var)
        self._detail_row(info_body, "Route", self.current_route_var)
        self._detail_row(info_body, "Schedule", self.current_schedule_var)
        self._detail_row(info_body, "Fare", self.current_fare_var)
        self._detail_row(info_body, "Seats Left", self.current_availability_var)

        button_row = tk.Frame(form_content, bg=CARD)
        button_row.pack(fill="x", pady=(4, 0))
        ttk.Button(button_row, text="Book Ticket", style="Accent.TButton", command=self._book_ticket).pack(fill="x")
        ttk.Button(button_row, text="Clear Form", style="Ghost.TButton", command=self._clear_booking_form).pack(fill="x", pady=(10, 0))

        seat_card, seat_content = self._section_card(
            seat_outer,
            "Seat Map",
            "Green seats are open, red seats are taken, and blue shows your current selection.",
        )
        seat_card.pack(fill="both", expand=True)

        legend = tk.Frame(seat_content, bg=CARD)
        legend.pack(fill="x", pady=(0, 12))
        self._legend_chip(legend, SUCCESS, "Available")
        self._legend_chip(legend, DANGER, "Booked")
        self._legend_chip(legend, SELECTED, "Selected")

        bus_map_frame = tk.Frame(seat_content, bg=CARD)
        bus_map_frame.pack(fill="both", expand=True)
        bus_map_frame.grid_columnconfigure(3, minsize=28)

        tk.Label(bus_map_frame, text="", bg=CARD, fg=MUTED).grid(row=0, column=0, padx=(0, 10), pady=(0, 8))
        for col in range(COLS):
            tk.Label(
                bus_map_frame,
                text=str(col + 1),
                bg=CARD,
                fg=MUTED,
                font=(FONT, 10, "bold"),
            ).grid(row=0, column=SEAT_COLUMN_POSITIONS[col], padx=6, pady=(0, 8))

        row_labels = ["A", "B", "C", "D"]
        for row in range(ROWS):
            tk.Label(
                bus_map_frame,
                text=row_labels[row],
                bg=CARD,
                fg=MUTED,
                font=(FONT, 10, "bold"),
            ).grid(row=row + 1, column=0, padx=(0, 10), pady=6)
            for col in range(COLS):
                seat_label = f"{row_labels[row]}{col + 1}"
                btn = tk.Button(
                    bus_map_frame,
                    text=seat_label,
                    width=7,
                    height=2,
                    bg=SUCCESS_DARK,
                    fg="#ffffff",
                    activebackground=SUCCESS,
                    activeforeground="#ffffff",
                    relief="flat",
                    bd=0,
                    cursor="hand2",
                    font=(FONT, 9, "bold"),
                    command=lambda r=row, c=col: self._select_seat(r, c),
                )
                btn.grid(row=row + 1, column=SEAT_COLUMN_POSITIONS[col], padx=6, pady=6, sticky="nsew")
                self.seat_buttons[(row, col)] = btn

    def _build_manage_tab(self, parent):
        parent.columnconfigure(0, weight=3)
        parent.columnconfigure(1, weight=2)
        parent.rowconfigure(0, weight=1)

        left = tk.Frame(parent, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right = tk.Frame(parent, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right.rowconfigure(1, weight=1)

        bookings_card, bookings_content = self._section_card(
            left,
            "Passenger Bookings",
            "Use the live list to review passengers and cancel a seat when needed.",
        )
        bookings_card.pack(fill="both", expand=True)

        bookings_container = tk.Frame(bookings_content, bg=CARD)
        bookings_container.pack(fill="both", expand=True)
        columns = ("name", "phone", "bus_id", "seat", "route", "fare")
        self.booking_tree = ttk.Treeview(bookings_container, columns=columns, show="headings", selectmode="browse")
        booking_columns = [
            ("name", "Passenger", 150),
            ("phone", "Phone", 120),
            ("bus_id", "Bus ID", 90),
            ("seat", "Seat", 80),
            ("route", "Route", 180),
            ("fare", "Fare", 90),
        ]
        for key, heading, width in booking_columns:
            self.booking_tree.heading(key, text=heading)
            self.booking_tree.column(key, width=width, anchor="center", stretch=True)
        booking_scroll = ttk.Scrollbar(bookings_container, orient="vertical", command=self.booking_tree.yview)
        self.booking_tree.configure(yscrollcommand=booking_scroll.set)
        self.booking_tree.pack(side="left", fill="both", expand=True)
        booking_scroll.pack(side="right", fill="y")

        right_top_card, right_top_content = self._section_card(
            right,
            "Actions",
            "Save or load the current state, then cancel the selected booking if required.",
        )
        right_top_card.pack(fill="x", pady=(0, 10))
        ttk.Button(right_top_content, text="Save Data", style="Accent.TButton", command=self._save_data).pack(fill="x")
        ttk.Button(right_top_content, text="Load Data", style="Ghost.TButton", command=self._load_data).pack(fill="x", pady=(10, 0))
        ttk.Button(right_top_content, text="Refresh Views", style="Ghost.TButton", command=self.refresh_all).pack(fill="x", pady=(10, 0))
        ttk.Button(right_top_content, text="Cancel Selected Booking", style="Danger.TButton", command=self._cancel_selected_booking).pack(fill="x", pady=(10, 0))

        log_card, log_content = self._section_card(
            right,
            "Activity Log",
            "Recent actions stay visible here, while the file-based history keeps a permanent audit trail.",
        )
        log_card.pack(fill="both", expand=True)

        log_container = tk.Frame(log_content, bg=CARD)
        log_container.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_container,
            bg=CARD_ALT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=(FONT, 9),
            wrap="word",
            padx=12,
            pady=12,
            height=14,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        log_scroll = ttk.Scrollbar(log_container, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set, state="disabled")
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

    def _legend_chip(self, parent, color, text):
        chip = tk.Frame(parent, bg=CARD)
        chip.pack(side="left", padx=(0, 18))
        tk.Frame(chip, bg=color, width=14, height=14).pack(side="left")
        tk.Label(chip, text=text, bg=CARD, fg=TEXT, font=(FONT, 9, "bold")).pack(side="left", padx=(8, 0))

    def _load_saved_data_on_startup(self):
        if not os.path.exists(self.system.data_file):
            self.startup_message = "Application ready."
            return

        success, message = self.system.load_from_file()
        if success:
            self.startup_message = message
        else:
            self.startup_message = f"Startup warning: {message}"

    def _set_status(self, text):
        self.status_text.set(text)

    def _append_log(self, text):
        if not self.log_text:
            return

        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {text}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_seat_selection(self):
        self.selected_row.set(-1)
        self.selected_col.set(-1)
        self.selected_seat_label.set("No seat selected")

    def _seat_label_to_indices(self, seat_label):
        seat_label = seat_label.strip().upper()
        if len(seat_label) < 2:
            raise ValueError(f"Invalid seat label: {seat_label}")

        row_letter = seat_label[0]
        if row_letter not in ["A", "B", "C", "D"]:
            raise ValueError(f"Invalid seat label: {seat_label}")

        row = ord(row_letter) - ord("A")
        try:
            col = int(seat_label[1:]) - 1
        except ValueError as exc:
            raise ValueError(f"Invalid seat label: {seat_label}") from exc

        if row < 0 or row >= ROWS or col < 0 or col >= COLS:
            raise ValueError(f"Invalid seat label: {seat_label}")
        return row, col

    def _get_current_bus(self):
        destination = self.selected_destination.get().strip()
        if not destination:
            return None
        return self.system.get_bus_by_destination(destination)

    def _refresh_destination_choices(self):
        destinations = self.system.get_available_destinations()
        if self.destination_combo:
            self.destination_combo["values"] = destinations

        current = self.selected_destination.get().strip()
        if destinations:
            if current not in destinations:
                self.selected_destination.set(destinations[0])
                self._clear_seat_selection()
                return True
            return False

        if current:
            self.selected_destination.set("")
            self._clear_seat_selection()
            return True
        return False

    def _refresh_summary_cards(self):
        total_buses = len(self.system.buses)
        total_booked = sum(summary["booked_seats"] for summary in self.system.get_bus_summaries())
        total_available = sum(summary["available_seats"] for summary in self.system.get_bus_summaries())
        active_bookings = len(self.system.passengers)

        self.metric_total_buses.set(str(total_buses))
        self.metric_booked_seats.set(str(total_booked))
        self.metric_available_seats.set(str(total_available))
        self.metric_active_bookings.set(str(active_bookings))

    def _refresh_current_bus_details(self):
        bus = self._get_current_bus()
        if bus:
            self.current_bus_id_var.set(bus.get_bus_id())
            self.current_route_var.set(f"{bus.get_source()} -> {bus.get_destination()}")
            self.current_schedule_var.set(f"{bus.get_departure()}  |  {bus.get_arrival()}")
            self.current_fare_var.set(f"Rs. {bus.fare}")
            self.current_availability_var.set(f"{bus.get_available_seat_count()} / {ROWS * COLS} seats open")
        else:
            self.current_bus_id_var.set("No bus selected")
            self.current_route_var.set("--")
            self.current_schedule_var.set("--")
            self.current_fare_var.set("--")
            self.current_availability_var.set("--")

    def _populate_bus_tree(self):
        if not self.bus_tree:
            return

        for item in self.bus_tree.get_children():
            self.bus_tree.delete(item)

        for summary in self.system.get_bus_summaries():
            self.bus_tree.insert(
                "",
                "end",
                values=(
                    summary["bus_id"],
                    summary["source"],
                    summary["destination"],
                    summary["departure"],
                    summary["arrival"],
                    f"Rs. {summary['fare']}",
                    f"{summary['available_seats']}/16",
                ),
            )

    def _populate_booking_tree(self):
        if not self.booking_tree:
            return

        for item in self.booking_tree.get_children():
            self.booking_tree.delete(item)

        for booking in self.system.get_booking_summary():
            self.booking_tree.insert(
                "",
                "end",
                values=(
                    booking["name"],
                    booking["phone"],
                    booking["bus_id"],
                    booking["seat"],
                    booking["route"],
                    f"Rs. {booking['fare']}",
                ),
            )

    def _sync_bus_tree_selection(self):
        if not self.bus_tree:
            return

        destination = self.selected_destination.get().strip()
        if not destination:
            selection = self.bus_tree.selection()
            if selection:
                self.bus_tree.selection_remove(*selection)
            return

        for item in self.bus_tree.get_children():
            values = self.bus_tree.item(item, "values")
            if len(values) >= 3 and values[2] == destination:
                self.bus_tree.selection_set(item)
                self.bus_tree.see(item)
                return

    def _refresh_seat_grid(self):
        bus = self._get_current_bus()
        if not bus:
            for (row, col), button in self.seat_buttons.items():
                button.configure(text=f"{chr(65 + row)}{col + 1}", state="disabled", bg=CARD_ALT, activebackground=CARD_ALT, cursor="arrow")
            return

        for (row, col), button in self.seat_buttons.items():
            seat_label = f"{chr(65 + row)}{col + 1}"
            booked = bus.is_seat_booked(row, col)
            selected = row == self.selected_row.get() and col == self.selected_col.get()

            if booked:
                button.configure(
                    text=seat_label,
                    state="disabled",
                    bg=DANGER_DARK,
                    fg="#ffffff",
                    activebackground=DANGER_DARK,
                    activeforeground="#ffffff",
                    cursor="arrow",
                )
            elif selected:
                button.configure(
                    text=seat_label,
                    state="normal",
                    bg=SELECTED,
                    fg="#ffffff",
                    activebackground=ACCENT_HOVER,
                    activeforeground="#ffffff",
                    cursor="hand2",
                )
            else:
                button.configure(
                    text=seat_label,
                    state="normal",
                    bg=SUCCESS_DARK,
                    fg="#ffffff",
                    activebackground=SUCCESS,
                    activeforeground="#ffffff",
                    cursor="hand2",
                )

    def refresh_all(self):
        self._refresh_destination_choices()
        self._refresh_summary_cards()
        self._populate_bus_tree()
        self._populate_booking_tree()
        self._refresh_current_bus_details()
        self._sync_bus_tree_selection()
        self._refresh_seat_grid()

    def _on_bus_tree_select(self, event=None):
        selection = self.bus_tree.selection() if self.bus_tree else []
        if not selection:
            return

        values = self.bus_tree.item(selection[0], "values")
        if len(values) < 3:
            return

        destination = values[2]
        self.selected_destination.set(destination)
        self._clear_seat_selection()
        self._refresh_current_bus_details()
        self._refresh_seat_grid()
        self._set_status(f"Loaded route to {destination}.")

    def _use_selected_overview_route(self):
        selection = self.bus_tree.selection() if self.bus_tree else []
        if not selection:
            messagebox.showwarning("Route Selection", "Select a bus route from the table first.")
            return

        self.notebook.select(self.booking_tab)
        values = self.bus_tree.item(selection[0], "values")
        if len(values) >= 3:
            self.selected_destination.set(values[2])
            self._clear_seat_selection()
            self._refresh_current_bus_details()
            self._refresh_seat_grid()
            self._set_status(f"Route {values[2]} loaded into the booking tab.")

    def _on_destination_selected(self, event=None):
        self._clear_seat_selection()
        self._refresh_current_bus_details()
        self._sync_bus_tree_selection()
        self._refresh_seat_grid()
        self._set_status(f"Route updated to {self.selected_destination.get()}.")

    def _select_seat(self, row, col):
        bus = self._get_current_bus()
        if not bus:
            messagebox.showwarning("Seat Selection", "Select a destination first.")
            return

        if bus.is_seat_booked(row, col):
            messagebox.showerror("Seat Selection", f"Seat {self.system.format_seat(row, col)} is already booked.")
            return

        self.selected_row.set(row)
        self.selected_col.set(col)
        self.selected_seat_label.set(self.system.format_seat(row, col))
        self._refresh_seat_grid()
        self._set_status(f"Seat {self.selected_seat_label.get()} selected.")

    def _clear_booking_form(self):
        self.passenger_name.set("")
        self.passenger_phone.set("")
        self._clear_seat_selection()
        self._refresh_seat_grid()
        self._set_status("Booking form cleared.")

    def _book_ticket(self):
        destination = self.selected_destination.get().strip()
        name = self.passenger_name.get().strip()
        phone = self.passenger_phone.get().strip()
        row = self.selected_row.get()
        col = self.selected_col.get()

        if row < 0 or col < 0:
            messagebox.showwarning("Book Ticket", "Please choose a seat from the seat map first.")
            return

        try:
            passenger, bus = self.system.book_ticket_by_details(destination, name, phone, row, col)
        except ValueError as exc:
            messagebox.showerror("Book Ticket", str(exc))
            self._set_status(str(exc))
            return

        seat_label = self.system.format_seat(row, col)
        self._clear_booking_form()
        self.refresh_all()
        self._append_log(
            f"Booked {seat_label} on {bus.get_bus_id()} for {passenger.get_name()}."
        )
        self._set_status(f"Booked {seat_label} on {bus.get_bus_id()} for {passenger.get_name()}.")
        messagebox.showinfo(
            "Booking Successful",
            f"Seat {seat_label} on bus {bus.get_bus_id()} was booked for {passenger.get_name()}.",
        )

    def _cancel_selected_booking(self):
        if not self.booking_tree:
            return

        selection = self.booking_tree.selection()
        if not selection:
            messagebox.showwarning("Cancel Booking", "Select a booking from the list first.")
            return

        values = self.booking_tree.item(selection[0], "values")
        if len(values) < 4:
            messagebox.showerror("Cancel Booking", "The selected row does not contain enough booking data.")
            return

        name, phone, bus_id, seat_label = values[:4]
        try:
            row, col = self._seat_label_to_indices(seat_label)
            passenger, bus = self.system.cancel_booking_by_bus_and_seat(bus_id, row, col)
        except ValueError as exc:
            messagebox.showerror("Cancel Booking", str(exc))
            self._set_status(str(exc))
            return

        self.refresh_all()
        message = f"Cancelled seat {seat_label} for {passenger.get_name()} on bus {bus.get_bus_id()}."
        self._append_log(message)
        self._set_status(message)
        messagebox.showinfo("Booking Cancelled", message)

    def _save_data(self):
        success, message = self.system.save_to_file()
        self.refresh_all()
        self._append_log(message)
        self._set_status(message)
        if success:
            messagebox.showinfo("Save Data", message)
        else:
            messagebox.showerror("Save Data", message)

    def _load_data(self):
        success, message = self.system.load_from_file()
        self._clear_seat_selection()
        self.refresh_all()
        self._append_log(message)
        self._set_status(message)
        if success:
            messagebox.showinfo("Load Data", message)
        else:
            messagebox.showwarning("Load Data", message)

    def _on_close(self):
        if messagebox.askyesno(
            "Exit Application",
            "Do you want to save the current reservations before closing?",
        ):
            success, message = self.system.save_to_file()
            self._append_log(message)
            self._set_status(message)
            if not success:
                messagebox.showerror("Save Data", message)
                return

        self.destroy()


def run_app():
    app = BusReservationApp()
    app.mainloop()


if __name__ == "__main__":
    run_app()
