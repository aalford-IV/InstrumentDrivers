"""
GUI for Korad PS Driver using PyQt6.

This application provides a graphical interface to control and
monitor Korad KD3000/6000 series programmable power supplies.
"""

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QGroupBox, QFormLayout,
    QTextEdit, QDoubleSpinBox, QCheckBox, QStatusBar, QMessageBox,
    QComboBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import serial.tools.list_ports

from korad_ps_driver import KoradPS


class MeasurementThread(QThread):
    """Thread for performing measurements to avoid blocking the GUI."""

    measurement_done = pyqtSignal(float, float, dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, ps):
        super().__init__()
        self.ps = ps

    def run(self):
        try:
            voltage, current = self.ps.get_measurements()
            status = self.ps.get_status()
            self.measurement_done.emit(voltage, current, status)
        except Exception as e:
            self.error_occurred.emit(str(e))


class KoradPSGUI(QMainWindow):
    """Main GUI window for Korad PS control."""

    def __init__(self):
        super().__init__()
        self.ps = None
        self.measurement_thread = None
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Korad PS Control Panel")
        self.setGeometry(100, 100, 600, 500)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Connection section
        self.create_connection_section(main_layout)

        # Control section
        self.create_control_section(main_layout)

        # Status section
        self.create_status_section(main_layout)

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

        # Port selection
        connection_layout.addWidget(QLabel("Serial Port:"))
        self.port_combo = QComboBox()
        self.populate_ports()
        connection_layout.addWidget(self.port_combo)

        # Refresh ports button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.populate_ports)
        connection_layout.addWidget(refresh_btn)

        # Connect button
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect_instrument)
        connection_layout.addWidget(self.connect_btn)

        # Disconnect button
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.clicked.connect(self.disconnect_instrument)
        self.disconnect_btn.setEnabled(False)
        connection_layout.addWidget(self.disconnect_btn)

        parent_layout.addWidget(connection_group)

    def create_control_section(self, parent_layout):
        """Create the control section."""
        control_group = QGroupBox("Power Supply Control")
        control_layout = QVBoxLayout(control_group)

        # Settings form
        settings_layout = QHBoxLayout()

        # Voltage and current settings
        voltage_current_group = QGroupBox("Set Values")
        vc_layout = QFormLayout(voltage_current_group)

        self.voltage_spin = QDoubleSpinBox()
        self.voltage_spin.setRange(0, 60)  # Typical range for KD3000 series
        self.voltage_spin.setDecimals(3)
        self.voltage_spin.setSingleStep(0.1)
        vc_layout.addRow("Voltage (V):", self.voltage_spin)

        self.current_spin = QDoubleSpinBox()
        self.current_spin.setRange(0, 10)  # Typical range
        self.current_spin.setDecimals(3)
        self.current_spin.setSingleStep(0.01)
        vc_layout.addRow("Current (A):", self.current_spin)

        settings_layout.addWidget(voltage_current_group)

        # Protection settings
        protection_group = QGroupBox("Protection")
        prot_layout = QFormLayout(protection_group)

        self.ovp_spin = QDoubleSpinBox()
        self.ovp_spin.setRange(0, 60)
        self.ovp_spin.setDecimals(3)
        self.ovp_spin.setSingleStep(0.1)
        prot_layout.addRow("OVP (V):", self.ovp_spin)

        self.ocp_spin = QDoubleSpinBox()
        self.ocp_spin.setRange(0, 10)
        self.ocp_spin.setDecimals(3)
        self.ocp_spin.setSingleStep(0.01)
        prot_layout.addRow("OCP (A):", self.ocp_spin)

        settings_layout.addWidget(protection_group)

        control_layout.addLayout(settings_layout)

        # Control buttons
        buttons_layout = QHBoxLayout()

        self.set_btn = QPushButton("Set Values")
        self.set_btn.clicked.connect(self.set_values)
        self.set_btn.setEnabled(False)
        buttons_layout.addWidget(self.set_btn)

        self.output_btn = QPushButton("Output ON")
        self.output_btn.clicked.connect(self.toggle_output)
        self.output_btn.setEnabled(False)
        buttons_layout.addWidget(self.output_btn)

        self.measure_btn = QPushButton("Measure")
        self.measure_btn.clicked.connect(self.perform_measurement)
        self.measure_btn.setEnabled(False)
        buttons_layout.addWidget(self.measure_btn)

        control_layout.addLayout(buttons_layout)

        # Additional controls
        extra_layout = QHBoxLayout()

        self.beep_check = QCheckBox("Beep Enabled")
        self.beep_check.stateChanged.connect(self.set_beep)
        extra_layout.addWidget(self.beep_check)

        self.lock_check = QCheckBox("Panel Locked")
        self.lock_check.stateChanged.connect(self.set_lock)
        extra_layout.addWidget(self.lock_check)

        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        extra_layout.addWidget(save_btn)

        recall_btn = QPushButton("Recall Settings")
        recall_btn.clicked.connect(self.recall_settings)
        extra_layout.addWidget(recall_btn)

        control_layout.addLayout(extra_layout)

        parent_layout.addWidget(control_group)

    def create_status_section(self, parent_layout):
        """Create the status display section."""
        status_group = QGroupBox("Status & Measurements")
        status_layout = QVBoxLayout(status_group)

        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(150)
        self.status_text.setFont(QFont("Courier", 10))
        status_layout.addWidget(self.status_text)

        parent_layout.addWidget(status_group)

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
            QPushButton#output_on {
                background-color: #4CAF50;
                color: white;
            }
            QPushButton#output_off {
                background-color: #f44336;
                color: white;
            }
        """)

    def populate_ports(self):
        """Populate the serial ports combo box."""
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.port_combo.addItem(f"{port.device} - {port.description}")

        if not ports:
            self.port_combo.addItem("No ports found")

    def connect_instrument(self):
        """Connect to the power supply."""
        port_info = self.port_combo.currentText()
        if not port_info or port_info == "No ports found":
            QMessageBox.warning(self, "Error", "Please select a valid serial port.")
            return

        # Extract port name (before the dash)
        port = port_info.split(' - ')[0]

        try:
            self.ps = KoradPS(port)
            conn, ident = self.ps.connect()
            if conn:
                self.connect_btn.setEnabled(False)
                self.disconnect_btn.setEnabled(True)
                self.set_btn.setEnabled(True)
                self.output_btn.setEnabled(True)
                self.measure_btn.setEnabled(True)
                self.status_bar.showMessage(f"Connected to {port}")
                 # Append to status display
                current_text = self.status_text.toPlainText()
                if current_text:
                    current_text += "\n" + "="*30 + "\n"
                self.status_text.setPlainText(current_text + ident)

                # Scroll to bottom
                cursor = self.status_text.textCursor()
                cursor.movePosition(cursor.MoveOperation.End)
                self.status_text.setTextCursor(cursor)

                # Update UI with current settings
                self.update_ui_from_device()

                QMessageBox.information(self, "Success", "Successfully connected to power supply!")
            else:
                QMessageBox.critical(self, "Connection Error", "Failed to identify device.")
                self.ps = None

        except Exception as e:
            QMessageBox.critical(self, "Connection Error", f"Failed to connect: {str(e)}")
            self.status_bar.showMessage("Connection failed")

    def disconnect_instrument(self):
        """Disconnect from the instrument."""
        if self.ps:
            self.ps.disconnect()
            self.ps = None

        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.set_btn.setEnabled(False)
        self.output_btn.setEnabled(False)
        self.measure_btn.setEnabled(False)
        self.status_bar.showMessage("Disconnected")

    def update_ui_from_device(self):
        """Update UI controls with current device settings."""
        if not self.ps:
            return

        try:
            # Get current settings
            voltage = self.ps.get_voltage_setting()
            current = self.ps.get_current_setting()
            status = self.ps.get_status()

            self.voltage_spin.setValue(voltage)
            self.current_spin.setValue(current)

            # Update output button text
            if status.get('output_on', False):
                self.output_btn.setText("Output OFF")
                self.output_btn.setProperty("class", "output_off")
            else:
                self.output_btn.setText("Output ON")
                self.output_btn.setProperty("class", "output_on")

            self.output_btn.style().unpolish(self.output_btn)
            self.output_btn.style().polish(self.output_btn)

            # Update checkboxes
            self.beep_check.setChecked(status.get('beep_on', False))
            self.lock_check.setChecked(status.get('lock_on', False))

        except Exception as e:
            print(f"Failed to update UI: {e}")

    def set_values(self):
        """Set voltage, current, and protection values."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            voltage = self.voltage_spin.value()
            current = self.current_spin.value()
            ovp = self.ovp_spin.value()
            ocp = self.ocp_spin.value()

            self.ps.set_voltage(voltage)
            self.ps.set_current(current)

            if ovp > 0:
                self.ps.set_over_voltage_protection(ovp)
            if ocp > 0:
                self.ps.set_over_current_protection(ocp)

            self.status_bar.showMessage("Values set successfully")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set values: {str(e)}")

    def toggle_output(self):
        """Toggle the output on/off."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        try:
            status = self.ps.get_status()
            if status.get('output_on', False):
                self.ps.output_off()
                self.output_btn.setText("Output ON")
                self.output_btn.setProperty("class", "output_on")
                self.status_bar.showMessage("Output turned OFF")
            else:
                self.ps.output_on()
                self.output_btn.setText("Output OFF")
                self.output_btn.setProperty("class", "output_off")
                self.status_bar.showMessage("Output turned ON")

            self.output_btn.style().unpolish(self.output_btn)
            self.output_btn.style().polish(self.output_btn)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to toggle output: {str(e)}")

    def perform_measurement(self):
        """Perform measurements."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        # Disable measure button during measurement
        self.measure_btn.setEnabled(False)
        self.status_bar.showMessage("Measuring...")

        # Start measurement in separate thread
        self.measurement_thread = MeasurementThread(self.ps)
        self.measurement_thread.measurement_done.connect(self.on_measurement_done)
        self.measurement_thread.error_occurred.connect(self.on_measurement_error)
        self.measurement_thread.start()

    def on_measurement_done(self, voltage, current, status):
        """Handle successful measurement completion."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement completed")

        # Format status information
        status_text = f"Voltage: {voltage:.3f} V\n"
        status_text += f"Current: {current:.3f} A\n"
        status_text += f"Output: {'ON' if status.get('output_on', False) else 'OFF'}\n"
        status_text += f"Mode: {'CV' if status.get('mode_cv', False) else 'CC' if status.get('mode_cc', False) else 'Unknown'}\n"

        # Append to status display
        current_text = self.status_text.toPlainText()
        if current_text:
            current_text += "\n" + "="*30 + "\n"
        self.status_text.setPlainText(current_text + status_text)

        # Scroll to bottom
        cursor = self.status_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.status_text.setTextCursor(cursor)

    def on_measurement_error(self, error_msg):
        """Handle measurement error."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement failed")
        QMessageBox.critical(self, "Measurement Error", f"Failed to perform measurement: {error_msg}")

    def set_beep(self):
        """Set beep state."""
        if self.ps:
            enabled = self.beep_check.isChecked()
            self.ps.set_beep(enabled)

    def set_lock(self):
        """Set panel lock state."""
        if self.ps:
            enabled = self.lock_check.isChecked()
            self.ps.set_lock(enabled)

    def save_settings(self):
        """Save current settings to memory."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        # For simplicity, save to memory slot 1
        try:
            self.ps.save_settings(1)
            QMessageBox.information(self, "Success", "Settings saved to memory slot 1.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save settings: {str(e)}")

    def recall_settings(self):
        """Recall settings from memory."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        # For simplicity, recall from memory slot 1
        try:
            self.ps.recall_settings(1)
            self.update_ui_from_device()
            QMessageBox.information(self, "Success", "Settings recalled from memory slot 1.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to recall settings: {str(e)}")

    def closeEvent(self, event):
        """Handle application close event."""
        if self.ps:
            self.ps.disconnect()
        event.accept()


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern style

    window = KoradPSGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()