"""
GUI for GPD-X303S Driver using PyQt6.

This application provides a graphical interface to control and
monitor GW Instek GPD-X303S series programmable power supplies.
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
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import serial.tools.list_ports
import time

from gpd_x303s_driver import GPDX303S


class MeasurementThread(QThread):
    """Thread for performing measurements to avoid blocking the GUI."""

    measurement_done = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, ps):
        super().__init__()
        self.ps = ps

    def run(self):
        try:
            measurements = self.ps.get_all_measurements()
            self.measurement_done.emit(measurements)
        except Exception as e:
            self.error_occurred.emit(str(e))


class GPDX303SGUI(QMainWindow):
    """Main GUI window for GPD-X303S control."""

    def __init__(self):
        super().__init__()
        self.ps = None
        self.measurement_thread = None
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("GPD-X303S Control Panel")
        self.setGeometry(100, 100, 800, 600)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Connection section
        self.create_connection_section(main_layout)

        # Channel control section (tabbed for multiple channels)
        self.create_channel_control_section(main_layout)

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

        # Baud rate selection
        connection_layout.addWidget(QLabel("Baud Rate:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "57600", "115200"])
        self.baud_combo.setCurrentText("9600")
        connection_layout.addWidget(self.baud_combo)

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

    def create_channel_control_section(self, parent_layout):
        """Create the channel control section with tabs."""
        control_group = QGroupBox("Channel Control")
        control_layout = QVBoxLayout(control_group)

        # Tab widget for channels
        self.tab_widget = QTabWidget()
        self.channel_tabs = []
        self.channel_widgets = []

        # Create tabs for up to 4 channels (will be enabled based on connected device)
        for i in range(4):
            tab = QWidget()
            self.create_channel_tab(tab, i + 1)
            self.tab_widget.addTab(tab, f"CH{i + 1}")
            self.channel_tabs.append(tab)
            self.channel_widgets.append(self.create_channel_widget(i + 1))

        # Initially disable tabs 3 and 4
        self.tab_widget.setTabEnabled(2, False)
        self.tab_widget.setTabEnabled(3, False)

        control_layout.addWidget(self.tab_widget)

        # Global controls
        global_layout = QHBoxLayout()

        self.measure_btn = QPushButton("Measure All")
        self.measure_btn.clicked.connect(self.perform_measurement)
        self.measure_btn.setEnabled(False)
        global_layout.addWidget(self.measure_btn)

        self.beep_check = QCheckBox("Beep Enabled")
        self.beep_check.stateChanged.connect(self.set_beep)
        global_layout.addWidget(self.beep_check)

        self.lock_check = QCheckBox("Panel Locked")
        self.lock_check.stateChanged.connect(self.set_lock)
        global_layout.addWidget(self.lock_check)

        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        global_layout.addWidget(save_btn)

        recall_btn = QPushButton("Recall Settings")
        recall_btn.clicked.connect(self.recall_settings)
        global_layout.addWidget(recall_btn)

        control_layout.addLayout(global_layout)

        parent_layout.addWidget(control_group)

    def create_channel_tab(self, tab, channel_num):
        """Create a tab for a specific channel."""
        layout = QVBoxLayout(tab)

        # Get the channel widget
        channel_widget = self.channel_widgets[channel_num - 1]
        layout.addWidget(channel_widget)

    def create_channel_widget(self, channel_num):
        """Create control widget for a channel."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Settings form
        settings_group = QGroupBox(f"Channel {channel_num} Settings")
        settings_layout = QFormLayout(settings_group)

        # Voltage setting
        voltage_layout = QHBoxLayout()
        self.voltage_spin = QDoubleSpinBox()
        self.voltage_spin.setRange(0, 32)  # Max 32V for most models
        self.voltage_spin.setDecimals(3)
        self.voltage_spin.setSingleStep(0.1)
        voltage_layout.addWidget(self.voltage_spin)

        set_v_btn = QPushButton("Set V")
        set_v_btn.clicked.connect(lambda: self.set_channel_voltage(channel_num))
        voltage_layout.addWidget(set_v_btn)

        settings_layout.addRow("Voltage (V):", voltage_layout)

        # Current setting
        current_layout = QHBoxLayout()
        self.current_spin = QDoubleSpinBox()
        self.current_spin.setRange(0, 5)  # Max 5A for most models
        self.current_spin.setDecimals(3)
        self.current_spin.setSingleStep(0.01)
        current_layout.addWidget(self.current_spin)

        set_i_btn = QPushButton("Set I")
        set_i_btn.clicked.connect(lambda: self.set_channel_current(channel_num))
        current_layout.addWidget(set_i_btn)

        settings_layout.addRow("Current (A):", current_layout)

        layout.addWidget(settings_group)

        # Output control
        output_group = QGroupBox(f"Channel {channel_num} Output")
        output_layout = QHBoxLayout(output_group)

        self.output_btn = QPushButton("Output ON")
        self.output_btn.clicked.connect(lambda: self.toggle_channel_output(channel_num))
        output_layout.addWidget(self.output_btn)

        # Store references for later access
        setattr(self, f"ch{channel_num}_voltage_spin", self.voltage_spin)
        setattr(self, f"ch{channel_num}_current_spin", self.current_spin)
        setattr(self, f"ch{channel_num}_output_btn", self.output_btn)

        layout.addWidget(output_group)

        return widget

    def create_status_section(self, parent_layout):
        """Create the status display section."""
        status_group = QGroupBox("Status & Measurements")
        status_layout = QVBoxLayout(status_group)

        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(200)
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
        port = port_info.split(" - ")[0]
        baudrate = int(self.baud_combo.currentText())

        try:
            self.ps = GPDX303S(port, baudrate=baudrate)
            if self.ps.connect():
                self.connect_btn.setEnabled(False)
                self.disconnect_btn.setEnabled(True)
                self.measure_btn.setEnabled(True)

                # Enable appropriate number of channel tabs
                for i in range(self.ps.num_channels):
                    self.tab_widget.setTabEnabled(i, True)
                for i in range(self.ps.num_channels, 4):
                    self.tab_widget.setTabEnabled(i, False)

                self.status_bar.showMessage(
                    f"Connected to {self.ps.num_channels}-channel GPD-X303S"
                )

                # Update UI with current settings
                self.update_ui_from_device()

                QMessageBox.information(
                    self,
                    "Success",
                    f"Successfully connected to {self.ps.num_channels}-channel GPD-X303S!",
                )
            else:
                QMessageBox.critical(
                    self, "Connection Error", "Failed to identify GPD-X303S device."
                )
                self.ps = None

        except Exception as e:
            QMessageBox.critical(
                self, "Connection Error", f"Failed to connect: {str(e)}"
            )
            self.status_bar.showMessage("Connection failed")

    def disconnect_instrument(self):
        """Disconnect from the instrument."""
        if self.ps:
            self.ps.disconnect()
            self.ps = None

        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.measure_btn.setEnabled(False)

        # Disable all channel tabs except first
        for i in range(4):
            self.tab_widget.setTabEnabled(i, i == 0)

        self.status_bar.showMessage("Disconnected")

    def update_ui_from_device(self):
        """Update UI controls with current device settings."""
        if not self.ps:
            return

        try:
            for ch in range(1, self.ps.num_channels + 1):
                # Get current settings
                voltage = self.ps.get_voltage_setting(ch)
                current = self.ps.get_current_setting(ch)
                output_on = self.ps.get_output_status(ch)

                # Update spin boxes
                voltage_spin = getattr(self, f"ch{ch}_voltage_spin")
                current_spin = getattr(self, f"ch{ch}_current_spin")
                output_btn = getattr(self, f"ch{ch}_output_btn")

                voltage_spin.setValue(voltage)
                current_spin.setValue(current)

                # Update output button
                if output_on:
                    output_btn.setText("Output OFF")
                    output_btn.setProperty("class", "output_off")
                else:
                    output_btn.setText("Output ON")
                    output_btn.setProperty("class", "output_on")

                output_btn.style().unpolish(output_btn)
                output_btn.style().polish(output_btn)

        except Exception as e:
            print(f"Failed to update UI: {e}")

    def set_channel_voltage(self, channel):
        """Set voltage for a specific channel."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        voltage_spin = getattr(self, f"ch{channel}_voltage_spin")
        voltage = voltage_spin.value()

        try:
            self.ps.set_voltage(voltage, channel)
            self.status_bar.showMessage(f"CH{channel} voltage set to {voltage:.3f}V")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set voltage: {str(e)}")

    def set_channel_current(self, channel):
        """Set current for a specific channel."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        current_spin = getattr(self, f"ch{channel}_current_spin")
        current = current_spin.value()

        try:
            self.ps.set_current(current, channel)
            self.status_bar.showMessage(f"CH{channel} current set to {current:.3f}A")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set current: {str(e)}")

    def toggle_channel_output(self, channel):
        """Toggle output for a specific channel."""
        if not self.ps:
            QMessageBox.warning(self, "Error", "Not connected to instrument.")
            return

        output_btn = getattr(self, f"ch{channel}_output_btn")

        try:
            status = self.ps.get_output_status(channel)
            if status:
                self.ps.output_off(channel)
                output_btn.setText("Output ON")
                output_btn.setProperty("class", "output_on")
                self.status_bar.showMessage(f"CH{channel} output turned OFF")
            else:
                self.ps.output_on(channel)
                output_btn.setText("Output OFF")
                output_btn.setProperty("class", "output_off")
                self.status_bar.showMessage(f"CH{channel} output turned ON")

            output_btn.style().unpolish(output_btn)
            output_btn.style().polish(output_btn)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to toggle output: {str(e)}")

    def perform_measurement(self):
        """Perform measurements on all channels."""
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

    def on_measurement_done(self, measurements):
        """Handle successful measurement completion."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement completed")

        # Format measurements
        status_text = f"Measurements taken at {time.strftime('%H:%M:%S')}\n"
        for i, (voltage, current) in enumerate(measurements, 1):
            status_text += f"CH{i}: {voltage:.3f}V, {current:.3f}A\n"

        # Append to status display
        current_text = self.status_text.toPlainText()
        if current_text:
            current_text += "\n" + "=" * 40 + "\n"
        self.status_text.setPlainText(current_text + status_text)

        # Scroll to bottom
        cursor = self.status_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.status_text.setTextCursor(cursor)

    def on_measurement_error(self, error_msg):
        """Handle measurement error."""
        self.measure_btn.setEnabled(True)
        self.status_bar.showMessage("Measurement failed")
        QMessageBox.critical(
            self, "Measurement Error", f"Failed to perform measurement: {error_msg}"
        )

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
            QMessageBox.information(
                self, "Success", "Settings recalled from memory slot 1."
            )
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
    app.setStyle("Fusion")  # Modern style

    window = GPDX303SGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
