"""
GUI for DAQ970A Driver using PyQt6.

This application provides a graphical interface to control and
acquire data from the Keysight DAQ970A/DAQ973A.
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
    QComboBox,
    QListWidget,
    QTextEdit,
    QGroupBox,
    QFormLayout,
    QCheckBox,
    QSpinBox,
    QDoubleSpinBox,
    QSplitter,
    QStatusBar,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import pyvisa

from daq970a_driver import DAQ970A


class MeasurementThread(QThread):
    """Thread for performing measurements to avoid blocking the GUI."""

    measurement_done = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, daq, measurement_type, channels, params):
        super().__init__()
        self.daq = daq
        self.measurement_type = measurement_type
        self.channels = channels
        self.params = params

    def run(self):
        try:
            if self.measurement_type == "DC Voltage":
                result = self.daq.measure_voltage_dc(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "AC Voltage":
                result = self.daq.measure_voltage_ac(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "DC Current":
                result = self.daq.measure_current_dc(
                    self.channels, self.params.get("range")
                )
            elif self.measurement_type == "Resistance":
                result = self.daq.measure_resistance(
                    self.channels,
                    self.params.get("range"),
                    self.params.get("four_wire", False),
                )
            elif self.measurement_type == "Temperature":
                result = self.daq.measure_temperature(
                    self.channels,
                    self.params.get("probe_type", "TC"),
                    self.params.get("type", "J"),
                )
            else:
                raise ValueError(f"Unknown measurement type: {self.measurement_type}")

            self.measurement_done.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))


class DAQ970AGUI(QMainWindow):
    """Main GUI window for DAQ970A control."""

    def __init__(self):
        super().__init__()
        self.daq = None
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("DAQ970A Control Panel")
        self.setGeometry(100, 100, 1000, 700)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Connection section
        self.create_connection_section(main_layout)

        # Measurement section
        self.create_measurement_section(main_layout)

        # Results section
        self.create_results_section(main_layout)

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
        self.visa_input.addItem("USB0::0x2A8D::0x5001::MY12345678::INSTR")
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

    def create_measurement_section(self, parent_layout):
        """Create the measurement configuration section."""
        measurement_group = QGroupBox("Measurement Configuration")
        measurement_layout = QHBoxLayout(measurement_group)

        # Left side - measurement type and parameters
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Measurement type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Measurement Type:"))
        self.measurement_combo = QComboBox()
        self.measurement_combo.addItems(
            ["DC Voltage", "AC Voltage", "DC Current", "Resistance", "Temperature"]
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

        measurement_layout.addWidget(left_widget)

        # Right side - channel selection
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        right_layout.addWidget(QLabel("Available Channels:"))
        self.channel_list = QListWidget()
        self.channel_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.populate_channels()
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

        measurement_layout.addWidget(right_widget)

        parent_layout.addWidget(measurement_group)

    def create_parameters_form(self):
        """Create the parameters form based on measurement type."""
        # Clear existing form
        if hasattr(self, "params_layout"):
            # Remove old widgets
            while self.params_layout.count():
                child = self.params_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

        self.params_layout = QFormLayout(self.params_widget)

        measurement_type = self.measurement_combo.currentText()

        if measurement_type in ["DC Voltage", "AC Voltage"]:
            self.range_combo = QComboBox()
            self.range_combo.addItems(["Auto", "100mV", "1V", "10V", "100V", "300V"])
            self.params_layout.addRow("Range:", self.range_combo)

        elif measurement_type == "DC Current":
            self.range_combo = QComboBox()
            self.range_combo.addItems(
                ["Auto", "10uA", "100uA", "1mA", "10mA", "100mA", "1A", "3A"]
            )
            self.params_layout.addRow("Range:", self.range_combo)

        elif measurement_type == "Resistance":
            self.range_combo = QComboBox()
            self.range_combo.addItems(
                ["Auto", "100Ω", "1kΩ", "10kΩ", "100kΩ", "1MΩ", "10MΩ", "100MΩ", "1GΩ"]
            )
            self.params_layout.addRow("Range:", self.range_combo)

            self.four_wire_check = QCheckBox("4-wire measurement")
            self.params_layout.addRow("", self.four_wire_check)

        elif measurement_type == "Temperature":
            self.probe_combo = QComboBox()
            self.probe_combo.addItems(["TC", "RTD", "FRTD", "THERM", "FTHERM"])
            self.probe_combo.currentTextChanged.connect(self.on_probe_type_changed)
            self.params_layout.addRow("Probe Type:", self.probe_combo)

            self.type_combo = QComboBox()
            self.update_temperature_types()
            self.params_layout.addRow("Type:", self.type_combo)

    def create_results_section(self, parent_layout):
        """Create the results display section."""
        results_group = QGroupBox("Measurement Results")
        results_layout = QVBoxLayout(results_group)

        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setFont(QFont("Courier", 10))
        results_layout.addWidget(self.results_text)

        # Clear results button
        clear_btn = QPushButton("Clear Results")
        clear_btn.clicked.connect(self.clear_results)
        results_layout.addWidget(clear_btn)

        parent_layout.addWidget(results_group)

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
        """)

    def populate_channels(self):
        """Populate the channel list."""
        # DAQ970A typically has channels 101-120 for mainframe + modules
        # This is a simplified list
        channels = []
        for i in range(101, 121):  # 101-120
            channels.append(str(i))
        for i in range(201, 221):  # 201-220
            channels.append(str(i))

        self.channel_list.clear()
        self.channel_list.addItems(channels)

    def connect_instrument(self):
        """Connect to the DAQ970A instrument."""
        try:
            resource = self.visa_input.currentText().strip()
            if not resource:
                QMessageBox.warning(
                    self, "Error", "Please enter a VISA resource string."
                )
                return

            self.daq = DAQ970A(resource)
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.measure_btn.setEnabled(True)
            self.status_bar.showMessage(f"Connected to {resource}")
            QMessageBox.information(
                self, "Success", "Successfully connected to DAQ970A!"
            )

        except Exception as e:
            QMessageBox.critical(
                self, "Connection Error", f"Failed to connect: {str(e)}"
            )
            self.status_bar.showMessage("Connection failed")

    def disconnect_instrument(self):
        """Disconnect from the instrument."""
        if self.daq:
            self.daq.close()
            self.daq = None

        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.measure_btn.setEnabled(False)
        self.status_bar.showMessage("Disconnected")

    def find_resources(self):
        """Find available VISA resources and populate the combo box."""
        try:
            rm = pyvisa.ResourceManager()
            resources = rm.list_resources()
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

    def on_measurement_type_changed(self):
        """Handle measurement type change."""
        self.create_parameters_form()

    def on_probe_type_changed(self):
        """Handle probe type change for temperature measurements."""
        self.update_temperature_types()

    def update_temperature_types(self):
        """Update temperature type options based on probe type."""
        if hasattr(self, "type_combo"):
            probe_type = self.probe_combo.currentText()
            self.type_combo.clear()

            if probe_type in ["TC", "TCouple"]:
                self.type_combo.addItems(["B", "E", "J", "K", "N", "R", "S", "T"])
            elif probe_type in ["RTD", "FRTD"]:
                self.type_combo.addItems(["100", "1000"])
            elif probe_type in ["THERM", "FTHERM"]:
                self.type_combo.addItems(["2252", "5000", "10000"])

    def select_all_channels(self):
        """Select all channels."""
        for i in range(self.channel_list.count()):
            self.channel_list.item(i).setSelected(True)

    def select_none_channels(self):
        """Deselect all channels."""
        for i in range(self.channel_list.count()):
            self.channel_list.item(i).setSelected(False)

    def perform_measurement(self):
        """Perform the selected measurement."""
        if not self.daq:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        # Get selected channels
        selected_items = self.channel_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Error", "Please select at least one channel.")
            return

        channels = [int(item.text()) for item in selected_items]
        measurement_type = self.measurement_combo.currentText()

        # Get parameters
        params = {}
        if hasattr(self, "range_combo"):
            range_val = self.range_combo.currentText()
            if range_val != "Auto":
                # Convert to numeric value
                if range_val.endswith("mV"):
                    params["range"] = float(range_val[:-2]) / 1000
                elif range_val.endswith("V"):
                    params["range"] = float(range_val[:-1])
                elif range_val.endswith("uA"):
                    params["range"] = float(range_val[:-2]) / 1000000
                elif range_val.endswith("mA"):
                    params["range"] = float(range_val[:-2]) / 1000
                elif range_val.endswith("A"):
                    params["range"] = float(range_val[:-1])
                elif range_val.endswith("Ω"):
                    if range_val == "1GΩ":
                        params["range"] = 1000000000
                    elif range_val == "100MΩ":
                        params["range"] = 100000000
                    elif range_val == "10MΩ":
                        params["range"] = 10000000
                    elif range_val == "1MΩ":
                        params["range"] = 1000000
                    elif range_val == "100kΩ":
                        params["range"] = 100000
                    elif range_val == "10kΩ":
                        params["range"] = 10000
                    elif range_val == "1kΩ":
                        params["range"] = 1000
                    elif range_val == "100Ω":
                        params["range"] = 100

        if hasattr(self, "four_wire_check") and self.four_wire_check.isChecked():
            params["four_wire"] = True

        if hasattr(self, "probe_combo"):
            params["probe_type"] = self.probe_combo.currentText()

        if hasattr(self, "type_combo"):
            params["type"] = self.type_combo.currentText()

        # Disable measure button during measurement
        self.measure_btn.setEnabled(False)
        self.status_bar.showMessage("Performing measurement...")

        # Start measurement in separate thread
        self.measurement_thread = MeasurementThread(
            self.daq, measurement_type, channels, params
        )
        self.measurement_thread.measurement_done.connect(self.on_measurement_done)
        self.measurement_thread.error_occurred.connect(self.on_measurement_error)
        self.measurement_thread.start()

    def on_measurement_done(self, result):
        """Handle successful measurement completion."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement completed")

        # Format results
        result_text = f"Measurement: {self.measurement_combo.currentText()}\n"
        result_text += f"Channels: {[int(item.text()) for item in self.channel_list.selectedItems()]}\n"
        result_text += f"Results: {result}\n\n"

        # Append to results
        current_text = self.results_text.toPlainText()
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

    def clear_results(self):
        """Clear the results display."""
        self.results_text.clear()

    def closeEvent(self, event):
        """Handle application close event."""
        if self.daq:
            self.daq.close()
        event.accept()


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Modern style

    window = DAQ970AGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
