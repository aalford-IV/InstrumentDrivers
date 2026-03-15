"""
GUI for Keysight 34980A Driver using PyQt6.

This application provides a graphical interface to control and
acquire data from the Keysight 34980A Multifunction Switch/Measure Unit.
"""

import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QGroupBox,
    QFormLayout,
    QTextEdit,
    QDoubleSpinBox,
    QCheckBox,
    QStatusBar,
    QMessageBox,
    QComboBox,
    QTabWidget,
    QGridLayout,
    QListWidget,
    QSplitter,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import pyvisa

from keysight_34980a_driver import Keysight34980A


class MeasurementThread(QThread):
    """Thread for performing measurements to avoid blocking the GUI."""

    measurement_done = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, instr, measurement_type, channels, params):
        super().__init__()
        self.instr = instr
        self.measurement_type = measurement_type
        self.channels = channels
        self.params = params

    def run(self):
        try:
            if self.measurement_type == "DC Voltage":
                result = self.instr.measure_voltage_dc(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "AC Voltage":
                result = self.instr.measure_voltage_ac(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "DC Current":
                result = self.instr.measure_current_dc(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "AC Current":
                result = self.instr.measure_current_ac(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "Resistance":
                result = self.instr.measure_resistance(
                    self.channels,
                    self.params.get("range"),
                    self.params.get("four_wire", False),
                )
            elif self.measurement_type == "Frequency":
                result = self.instr.measure_frequency(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "Temperature":
                result = self.instr.measure_temperature(
                    self.channels,
                    self.params.get("probe_type", "TC"),
                    self.params.get("type", "J"),
                )
            else:
                raise ValueError(f"Unknown measurement type: {self.measurement_type}")

            self.measurement_done.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))


class Keysight34980AGUI(QMainWindow):
    """Main GUI window for 34980A control."""

    def __init__(self):
        super().__init__()
        self.instr = None
        self.measurement_thread = None
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Keysight 34980A Control Panel")
        self.setGeometry(100, 100, 1200, 800)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Connection section
        self.create_connection_section(main_layout)

        # Create tab widget for different functions
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Measurement tab
        self.create_measurement_tab()

        # Switching tab
        self.create_switching_tab()

        # System tab
        self.create_system_tab()

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Apply styling
        self.apply_styling()

    def create_connection_section(self, parent_layout):
        """Create the connection section."""
        connection_group = QGroupBox("Instrument Connection")
        connection_layout = QHBoxLayout(connection_group)

        # VISA resource input
        connection_layout.addWidget(QLabel("VISA Resource:"))
        self.visa_input = QComboBox()
        self.visa_input.setEditable(True)
        self.visa_input.addItem("USB0::0x0957::0x1A07::MY12345678::INSTR")
        connection_layout.addWidget(self.visa_input)

        # Connect button
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect_instrument)
        connection_layout.addWidget(self.connect_btn)

        # Disconnect button
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.clicked.connect(self.disconnect_instrument)
        self.disconnect_btn.setEnabled(False)
        connection_layout.addWidget(self.disconnect_btn)

        # Find resources button
        self.find_btn = QPushButton("Find Resources")
        self.find_btn.clicked.connect(self.find_resources)
        connection_layout.addWidget(self.find_btn)

        parent_layout.addWidget(connection_group)

    def create_measurement_tab(self):
        """Create the measurement tab."""
        measurement_widget = QWidget()
        measurement_layout = QVBoxLayout(measurement_widget)

        # Measurement configuration
        config_group = QGroupBox("Measurement Configuration")
        config_layout = QHBoxLayout(config_group)

        # Left side - measurement type and parameters
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Measurement type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Measurement Type:"))
        self.measurement_combo = QComboBox()
        self.measurement_combo.addItems(
            [
                "DC Voltage",
                "AC Voltage",
                "DC Current",
                "AC Current",
                "Resistance",
                "Frequency",
                "Temperature",
                "Continuity",
                "Diode",
            ]
        )
        self.measurement_combo.currentTextChanged.connect(
            self.on_measurement_type_changed
        )
        type_layout.addWidget(self.measurement_combo)
        left_layout.addLayout(type_layout)

        # Parameters form
        self.params_widget = QWidget()
        self.create_parameters_form()
        left_layout.addWidget(self.params_widget)

        # Measure button
        self.measure_btn = QPushButton("Measure")
        self.measure_btn.clicked.connect(self.perform_measurement)
        self.measure_btn.setEnabled(False)
        left_layout.addWidget(self.measure_btn)

        config_layout.addWidget(left_widget)

        # Right side - channel selection
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        right_layout.addWidget(QLabel("Available Channels:"))
        self.channel_list = QListWidget()
        self.channel_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        right_layout.addWidget(self.channel_list)

        # Select all/none buttons
        buttons_layout = QHBoxLayout()
        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(self.select_all_channels)
        buttons_layout.addWidget(select_all_btn)

        select_none_btn = QPushButton("Select None")
        select_none_btn.clicked.connect(self.select_none_channels)
        buttons_layout.addWidget(select_none_btn)

        right_layout.addLayout(buttons_layout)

        config_layout.addWidget(right_widget)

        measurement_layout.addWidget(config_group)

        # Results section
        results_group = QGroupBox("Measurement Results")
        results_layout = QVBoxLayout(results_group)

        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["Channel", "Value"])
        self.results_table.horizontalHeader().setStretchLastSection(True)
        results_layout.addWidget(self.results_table)

        # Results text area
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)
        results_layout.addWidget(self.results_text)

        measurement_layout.addWidget(results_group)

        self.tab_widget.addTab(measurement_widget, "Measurements")

    def create_switching_tab(self):
        """Create the switching/routing tab."""
        switching_widget = QWidget()
        switching_layout = QVBoxLayout(switching_widget)

        # Channel control section
        control_group = QGroupBox("Channel Control")
        control_layout = QHBoxLayout(control_group)

        # Channel selection
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        left_layout.addWidget(QLabel("Select Channels:"))
        self.switch_channel_list = QListWidget()
        self.switch_channel_list.setSelectionMode(
            QListWidget.SelectionMode.MultiSelection
        )
        left_layout.addWidget(self.switch_channel_list)

        # Control buttons
        buttons_widget = QWidget()
        buttons_layout = QVBoxLayout(buttons_widget)

        close_btn = QPushButton("Close Selected")
        close_btn.clicked.connect(self.close_selected_channels)
        buttons_layout.addWidget(close_btn)

        open_btn = QPushButton("Open Selected")
        open_btn.clicked.connect(self.open_selected_channels)
        buttons_layout.addWidget(open_btn)

        open_all_btn = QPushButton("Open All")
        open_all_btn.clicked.connect(self.open_all_channels)
        buttons_layout.addWidget(open_all_btn)

        left_layout.addWidget(buttons_widget)

        control_layout.addWidget(left_widget)

        # Channel status
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        right_layout.addWidget(QLabel("Channel Status:"))
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(2)
        self.status_table.setHorizontalHeaderLabels(["Channel", "Status"])
        self.status_table.horizontalHeader().setStretchLastSection(True)
        right_layout.addWidget(self.status_table)

        # Refresh status button
        refresh_btn = QPushButton("Refresh Status")
        refresh_btn.clicked.connect(self.refresh_channel_status)
        right_layout.addWidget(refresh_btn)

        control_layout.addWidget(right_widget)

        switching_layout.addWidget(control_group)

        self.tab_widget.addTab(switching_widget, "Switching")

    def create_system_tab(self):
        """Create the system information tab."""
        system_widget = QWidget()
        system_layout = QVBoxLayout(system_widget)

        # System information
        info_group = QGroupBox("System Information")
        info_layout = QVBoxLayout(info_group)

        self.system_text = QTextEdit()
        self.system_text.setReadOnly(True)
        info_layout.addWidget(self.system_text)

        # Refresh info button
        refresh_info_btn = QPushButton("Refresh System Info")
        refresh_info_btn.clicked.connect(self.refresh_system_info)
        info_layout.addWidget(refresh_info_btn)

        system_layout.addWidget(info_group)

        # Control buttons
        control_group = QGroupBox("System Controls")
        control_layout = QHBoxLayout(control_group)

        self_test_btn = QPushButton("Self Test")
        self_test_btn.clicked.connect(self.run_self_test)
        control_layout.addWidget(self_test_btn)

        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.reset_instrument)
        control_layout.addWidget(reset_btn)

        preset_btn = QPushButton("Preset")
        preset_btn.clicked.connect(self.preset_instrument)
        control_layout.addWidget(preset_btn)

        # Memory controls
        memory_layout = QVBoxLayout()
        memory_layout.addWidget(QLabel("Memory:"))

        memory_buttons_layout = QHBoxLayout()
        self.memory_combo = QComboBox()
        self.memory_combo.addItems(["1", "2", "3", "4"])
        memory_buttons_layout.addWidget(self.memory_combo)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_configuration)
        memory_buttons_layout.addWidget(save_btn)

        recall_btn = QPushButton("Recall")
        recall_btn.clicked.connect(self.recall_configuration)
        memory_buttons_layout.addWidget(recall_btn)

        memory_layout.addLayout(memory_buttons_layout)
        control_layout.addLayout(memory_layout)

        system_layout.addWidget(control_group)

        self.tab_widget.addTab(system_widget, "System")

    def create_parameters_form(self):
        """Create the parameters form based on measurement type."""
        # Clear existing form
        if hasattr(self, "params_layout"):
            # Remove existing widgets
            while self.params_widget.layout().count():
                child = self.params_widget.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

        self.params_layout = QFormLayout(self.params_widget)

        measurement_type = self.measurement_combo.currentText()

        if measurement_type in ["DC Voltage", "AC Voltage"]:
            # Range selection
            self.range_combo = QComboBox()
            self.range_combo.addItems(["Auto", "0.1V", "1V", "10V", "100V", "300V"])
            self.params_layout.addRow("Range:", self.range_combo)

        elif measurement_type in ["DC Current", "AC Current"]:
            # Range selection
            self.range_combo = QComboBox()
            self.range_combo.addItems(["Auto", "0.01A", "0.1A", "1A", "3A"])
            self.params_layout.addRow("Range:", self.range_combo)

        elif measurement_type == "Resistance":
            # Range selection
            self.range_combo = QComboBox()
            self.range_combo.addItems(
                ["Auto", "100Ω", "1kΩ", "10kΩ", "100kΩ", "1MΩ", "10MΩ", "100MΩ"]
            )
            self.params_layout.addRow("Range:", self.range_combo)

            # Four-wire checkbox
            self.four_wire_check = QCheckBox("Four-wire measurement")
            self.params_layout.addRow("", self.four_wire_check)

        elif measurement_type == "Frequency":
            # Expected frequency range
            self.range_combo = QComboBox()
            self.range_combo.addItems(
                ["Auto", "10Hz", "100Hz", "1kHz", "10kHz", "100kHz", "1MHz", "10MHz"]
            )
            self.params_layout.addRow("Expected Range:", self.range_combo)

        elif measurement_type == "Temperature":
            # Probe type
            self.probe_combo = QComboBox()
            self.probe_combo.addItems(["TC", "RTD", "FRTD", "THERM", "FTHERM"])
            self.probe_combo.currentTextChanged.connect(self.on_probe_type_changed)
            self.params_layout.addRow("Probe Type:", self.probe_combo)

            # Sensor type
            self.sensor_combo = QComboBox()
            self.update_sensor_types()
            self.params_layout.addRow("Sensor Type:", self.sensor_combo)

    def on_measurement_type_changed(self):
        """Handle measurement type change."""
        self.create_parameters_form()

    def on_probe_type_changed(self):
        """Handle probe type change for temperature measurements."""
        self.update_sensor_types()

    def update_sensor_types(self):
        """Update sensor types based on probe type."""
        if hasattr(self, "sensor_combo"):
            probe_type = self.probe_combo.currentText()
            self.sensor_combo.clear()

            if probe_type == "TC":
                self.sensor_combo.addItems(["J", "K", "T", "E", "R", "S", "B", "N"])
            elif probe_type in ["RTD", "FRTD"]:
                self.sensor_combo.addItems(["85", "91"])
            elif probe_type in ["THERM", "FTHERM"]:
                self.sensor_combo.addItems(["2200", "5000", "10000"])

    def apply_styling(self):
        """Apply custom styling to the GUI."""
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 1ex;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
            }
            QPushButton {
                padding: 5px 15px;
                border: 1px solid #cccccc;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e6e6e6;
            }
            QPushButton:pressed {
                background-color: #cccccc;
            }
            QPushButton:disabled {
                background-color: #f5f5f5;
                color: #999999;
            }
        """)

    def find_resources(self):
        """Find available VISA resources and populate the combo box."""
        try:
            rm = pyvisa.ResourceManager()
            resources = rm.list_resources()
            rm.close()

            if resources:
                # Clear existing items and add found resources
                self.visa_input.clear()
                for resource in resources:
                    self.visa_input.addItem(resource)
                self.status_bar.showMessage(f"Found {len(resources)} VISA resources")
            else:
                QMessageBox.information(
                    self, "No Resources", "No VISA resources found."
                )
                self.status_bar.showMessage("No VISA resources found")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to find resources: {str(e)}")
            self.status_bar.showMessage("Error finding VISA resources")

    def connect_instrument(self):
        """Connect to the instrument."""
        resource_string = self.visa_input.currentText().strip()

        if not resource_string:
            QMessageBox.warning(self, "Error", "Please enter a VISA resource string.")
            return

        try:
            self.instr = Keysight34980A(resource_string)
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.measure_btn.setEnabled(True)

            # Update channel lists
            self.populate_channels()

            # Refresh system info
            self.refresh_system_info()

            self.status_bar.showMessage(f"Connected to {resource_string}")

            QMessageBox.information(
                self, "Success", "Successfully connected to Keysight 34980A!"
            )

        except Exception as e:
            QMessageBox.critical(
                self, "Connection Error", f"Failed to connect: {str(e)}"
            )
            self.status_bar.showMessage("Connection failed")

    def disconnect_instrument(self):
        """Disconnect from the instrument."""
        if self.instr:
            self.instr.close()
            self.instr = None

        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.measure_btn.setEnabled(False)

        # Clear channel lists
        self.channel_list.clear()
        self.switch_channel_list.clear()

        self.status_bar.showMessage("Disconnected")

    def populate_channels(self):
        """Populate the channel lists."""
        if not self.instr:
            return

        # Clear existing items
        self.channel_list.clear()
        self.switch_channel_list.clear()

        # Get available channels
        channels = self.instr.get_available_channels()

        if channels:
            for channel in channels:
                self.channel_list.addItem(channel)
                self.switch_channel_list.addItem(channel)
        else:
            # Default channels if not available
            default_channels = [
                f"{slot}{ch:02d}" for slot in range(1, 9) for ch in range(1, 41)
            ]
            for channel in default_channels[:100]:  # Limit to reasonable number
                self.channel_list.addItem(channel)
                self.switch_channel_list.addItem(channel)

    def select_all_channels(self):
        """Select all channels in the measurement list."""
        for i in range(self.channel_list.count()):
            self.channel_list.item(i).setSelected(True)

    def select_none_channels(self):
        """Select no channels in the measurement list."""
        for i in range(self.channel_list.count()):
            self.channel_list.item(i).setSelected(False)

    def perform_measurement(self):
        """Perform a measurement."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        # Get selected channels
        selected_items = self.channel_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Error", "Please select at least one channel.")
            return

        channels = [item.text() for item in selected_items]
        measurement_type = self.measurement_combo.currentText()

        # Get parameters
        params = {}
        if hasattr(self, "range_combo"):
            range_text = self.range_combo.currentText()
            if range_text != "Auto":
                # Extract numeric value
                import re

                match = re.match(r"([\d.]+)", range_text)
                if match:
                    params["range"] = float(match.group(1))

        if measurement_type == "Resistance" and hasattr(self, "four_wire_check"):
            params["four_wire"] = self.four_wire_check.isChecked()

        if measurement_type == "Temperature":
            if hasattr(self, "probe_combo"):
                params["probe_type"] = self.probe_combo.currentText()
            if hasattr(self, "sensor_combo"):
                params["type"] = self.sensor_combo.currentText()

        # Disable measure button during measurement
        self.measure_btn.setEnabled(False)
        self.status_bar.showMessage("Measuring...")

        # Start measurement in separate thread
        self.measurement_thread = MeasurementThread(
            self.instr, measurement_type, channels, params
        )
        self.measurement_thread.measurement_done.connect(self.on_measurement_done)
        self.measurement_thread.error_occurred.connect(self.on_measurement_error)
        self.measurement_thread.start()

    def on_measurement_done(self, results):
        """Handle successful measurement completion."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement completed")

        # Update results table
        self.results_table.setRowCount(len(results))
        for i, (channel, value) in enumerate(
            zip(self.channel_list.selectedItems(), results)
        ):
            self.results_table.setItem(i, 0, QTableWidgetItem(channel.text()))
            self.results_table.setItem(i, 1, QTableWidgetItem(f"{value:.6g}"))

        # Update results text
        measurement_type = self.measurement_combo.currentText()
        result_text = f"Measurement: {measurement_type}\n"
        result_text += f"Time: {QApplication.instance().applicationDisplayName()}\n\n"

        for channel, value in zip(self.channel_list.selectedItems(), results):
            result_text += f"{channel.text()}: {value:.6g}\n"

        current_text = self.results_text.toPlainText()
        if current_text:
            current_text += "\n" + "=" * 50 + "\n"
        self.results_text.setPlainText(current_text + result_text)

        # Scroll to bottom
        cursor = self.results_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.results_text.setTextCursor(cursor)

    def on_measurement_error(self, error_msg):
        """Handle measurement error."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement failed")
        QMessageBox.critical(
            self, "Measurement Error", f"Failed to perform measurement: {error_msg}"
        )

    def close_selected_channels(self):
        """Close selected channels."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        selected_items = self.switch_channel_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Error", "Please select channels to close.")
            return

        channels = [item.text() for item in selected_items]

        try:
            self.instr.close_channels(channels)
            self.status_bar.showMessage(f"Closed channels: {', '.join(channels)}")
            self.refresh_channel_status()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to close channels: {str(e)}")

    def open_selected_channels(self):
        """Open selected channels."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        selected_items = self.switch_channel_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Error", "Please select channels to open.")
            return

        channels = [item.text() for item in selected_items]

        try:
            self.instr.open_channels(channels)
            self.status_bar.showMessage(f"Opened channels: {', '.join(channels)}")
            self.refresh_channel_status()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open channels: {str(e)}")

    def open_all_channels(self):
        """Open all channels."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            self.instr.open_all_channels()
            self.status_bar.showMessage("Opened all channels")
            self.refresh_channel_status()
        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Failed to open all channels: {str(e)}"
            )

    def refresh_channel_status(self):
        """Refresh the channel status display."""
        if not self.instr:
            return

        try:
            # Get all available channels
            channels = self.instr.get_available_channels()
            if not channels:
                channels = [
                    self.switch_channel_list.item(i).text()
                    for i in range(min(20, self.switch_channel_list.count()))
                ]

            # Get status for first 20 channels to avoid overwhelming
            display_channels = channels[:20]
            states = self.instr.get_channel_states(display_channels)

            # Update table
            self.status_table.setRowCount(len(display_channels))
            for i, (channel, state) in enumerate(zip(display_channels, states)):
                self.status_table.setItem(i, 0, QTableWidgetItem(channel))
                status_text = "Closed" if state else "Open"
                self.status_table.setItem(i, 1, QTableWidgetItem(status_text))

        except Exception as e:
            print(f"Failed to refresh channel status: {e}")

    def refresh_system_info(self):
        """Refresh system information display."""
        if not self.instr:
            return

        try:
            info_text = f"Instrument: {self.instr.query('*IDN?')}\n"
            info_text += f"Modules: {', '.join(self.instr.get_module_info())}\n"
            info_text += f"Available Channels: {', '.join(self.instr.get_available_channels())}\n"

            # Get status
            status = self.instr.get_status()
            info_text += f"Status: {status}\n"

            # Get errors
            error = self.instr.get_error()
            if error != '0,"No error"':
                info_text += f"Last Error: {error}\n"

            self.system_text.setPlainText(info_text)

        except Exception as e:
            self.system_text.setPlainText(f"Failed to get system info: {str(e)}")

    def run_self_test(self):
        """Run instrument self-test."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            result = self.instr.self_test()
            if result:
                QMessageBox.information(self, "Self Test", "Self-test passed!")
            else:
                QMessageBox.warning(self, "Self Test", "Self-test failed!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Self-test failed: {str(e)}")

    def reset_instrument(self):
        """Reset the instrument."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            self.instr.reset()
            self.status_bar.showMessage("Instrument reset")
            self.refresh_system_info()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Reset failed: {str(e)}")

    def preset_instrument(self):
        """Preset the instrument."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            self.instr.preset()
            self.status_bar.showMessage("Instrument preset")
            self.refresh_system_info()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Preset failed: {str(e)}")

    def save_configuration(self):
        """Save current configuration to memory."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        location = int(self.memory_combo.currentText())

        try:
            self.instr.save_configuration(location)
            QMessageBox.information(
                self, "Success", f"Configuration saved to location {location}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Failed to save configuration: {str(e)}"
            )

    def recall_configuration(self):
        """Recall configuration from memory."""
        if not self.instr:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        location = int(self.memory_combo.currentText())

        try:
            self.instr.recall_configuration(location)
            QMessageBox.information(
                self, "Success", f"Configuration recalled from location {location}"
            )
            self.refresh_system_info()
        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Failed to recall configuration: {str(e)}"
            )

    def closeEvent(self, event):
        """Handle application close event."""
        if self.instr:
            self.instr.close()
        event.accept()


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Modern style

    window = Keysight34980AGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
