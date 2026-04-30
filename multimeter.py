import tkinter as tk
from tkinter import ttk
from voltage_measurement import VoltageMeasurementFrame
from resistance_measurement import ResistanceMeasurementFrame
from capacitance_measurement import CapacitanceMeasurementFrame
class MultimeterFrame(tk.Frame):
    """Main frame for multimeter measurements with switchable measurement types."""

    BG_COLOR = "white"
    FG_COLOR = "black"

    MEASUREMENT_OPTIONS = {
        "Voltage": "⚡ Voltage",
        "Resistance": "🔧 Resistance",
        "Capacitance": "🔋 Capacitance"
    }

    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg=self.BG_COLOR)
        self.serial_conn = serial_conn
        self.current_subframe = None

        self._setup_ui()
        self._show_default_measurement()

    def _setup_ui(self):
        self._create_header()
        self._create_selector()
        self._create_measurement_container()

    def _create_header(self):
        header_frame = tk.Frame(self, bg=self.BG_COLOR)
        header_frame.pack(fill="x", pady=(20, 10))

        title_label = tk.Label(
            header_frame,
            text="Digital Multimeter",
            font=("Arial", 18, "bold"),
            fg=self.FG_COLOR,
            bg=self.BG_COLOR
        )
        title_label.pack(anchor="center")

    def _create_selector(self):
        selector_frame = tk.Frame(self, bg=self.BG_COLOR)
        selector_frame.pack(pady=(10, 10))

        selector_label = tk.Label(
            selector_frame,
            text="Select Measurement Type",
            font=("Arial", 12, "bold"),
            fg=self.FG_COLOR,
            bg=self.BG_COLOR
        )
        selector_label.pack(pady=(0, 5))

        self.selected_option = tk.StringVar()
        self.dropdown = ttk.Combobox(
            selector_frame,
            textvariable=self.selected_option,
            state="readonly",
            font=("Arial", 10),
            width=25,
            justify="center"
        )
        self.dropdown['values'] = list(self.MEASUREMENT_OPTIONS.values())
        self.dropdown.current(0)
        self.dropdown.pack()

        self.dropdown.bind("<<ComboboxSelected>>", self._on_selection_changed)

    def _create_measurement_container(self):
        self.measurement_container = tk.Frame(self, bg=self.BG_COLOR)
        self.measurement_container.pack(fill="both", expand=True, padx=10, pady=(10, 20))

    def _show_default_measurement(self):
        self._show_voltage_measurement()

    def _clear_current_subframe(self):
        if self.current_subframe:
            self.current_subframe.destroy()
            self.current_subframe = None

    def _on_selection_changed(self, event=None):
        selected_display = self.selected_option.get()
        measurement_type = next(
            (key for key, value in self.MEASUREMENT_OPTIONS.items() if value == selected_display), None
        )
        if measurement_type:
            self._switch_measurement_type(measurement_type)

    def _switch_measurement_type(self, measurement_type):
        measurement_methods = {
            "Voltage": self._show_voltage_measurement,
            "Resistance": self._show_resistance_measurement,
            "Capacitance": self._show_capacitance_measurement
        }

        method = measurement_methods.get(measurement_type)
        if method:
            method()

    def _show_voltage_measurement(self):
        self._clear_current_subframe()
        self.current_subframe = VoltageMeasurementFrame(self.measurement_container, self.serial_conn)
        self.current_subframe.pack(fill="both", expand=True)

    def _show_resistance_measurement(self):
        self._clear_current_subframe()
        self.current_subframe = ResistanceMeasurementFrame(self.measurement_container, self.serial_conn)
        self.current_subframe.pack(fill="both", expand=True)

    def _show_capacitance_measurement(self):
        self._clear_current_subframe()
        self.current_subframe = CapacitanceMeasurementFrame(self.measurement_container, self.serial_conn)
        self.current_subframe.pack(fill="both", expand=True)

    def get_current_measurement_type(self):
        selected_display = self.selected_option.get()
        for key, value in self.MEASUREMENT_OPTIONS.items():
            if value == selected_display:
                return key
        return "Voltage"

    def set_measurement_type(self, measurement_type):
        if measurement_type in self.MEASUREMENT_OPTIONS:
            display_value = self.MEASUREMENT_OPTIONS[measurement_type]
            self.selected_option.set(display_value)
            self._switch_measurement_type(measurement_type)

    def cleanup(self):
        self._clear_current_subframe()


