"""GUI for Tektronix TBS2000 / TBS2000B driver using PyQt6.

This GUI provides a simple interface to connect to the scope via VISA,
configure basic acquisition/trigger settings, and download waveform data.
"""

import pyqtgraph as pg
import pyvisa
from typing import Optional
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QTabWidget,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QTextEdit,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
import sys
import os
os.add_dll_directory("C:/Program Files/IVI Foundation/VISA/Win64/Lib_x64/msc")


from tektronix_tbs2000_driver import TektronixTBS2000


class WaveformFetchThread(QThread):
    """Thread to fetch waveform data without blocking the UI."""

    waveform_fetched = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, instrument: TektronixTBS2000, source: str, max_points: int):
        super().__init__()
        self.instrument = instrument
        self.source = source
        self.max_points = max_points

    def run(self):
        try:
            data = self.instrument.get_waveform(self.source, max_points=self.max_points)
            self.waveform_fetched.emit(data)
        except Exception as e:
            self.error_occurred.emit(str(e))


class TektronixTBS2000GUI(QMainWindow):
    """Main GUI for controlling Tektronix TBS2000/TBS2000B."""

    def __init__(self):
        super().__init__()
        self.scope: Optional[TektronixTBS2000] = None
        self.waveform_thread: Optional[WaveformFetchThread] = None
        self.init_ui()

    def init_ui(self):
        """Initialize the UI."""
        self.setWindowTitle("Tektronix TBS2000 Control")
        self.setGeometry(100, 100, 900, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        self.create_connection_section(layout)
        self.create_acquisition_section(layout)
        self.create_trigger_section(layout)
        self.create_channel_section(layout)
        self.create_timebase_section(layout)
        self.create_waveform_section(layout)
        self.create_tab_section(layout)
        #self.create_command_section(layout)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        self.apply_styling()

    def create_connection_section(self, parent_layout):
        box = QGroupBox("Connection")
        layout = QHBoxLayout(box)

        layout.addWidget(QLabel("VISA Resource:"))
        self.visa_combo = QComboBox()
        self.visa_combo.setEditable(True)
        self.visa_combo.addItem("USB0::0x0699::0x0363::C010101::INSTR")
        layout.addWidget(self.visa_combo)

        self.find_btn = QPushButton("Find Resources")
        self.find_btn.clicked.connect(self.pyfind_resources)
        layout.addWidget(self.find_btn)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect_instrument)
        layout.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.clicked.connect(self.disconnect_instrument)
        self.disconnect_btn.setEnabled(False)
        layout.addWidget(self.disconnect_btn)

        self.idn_label = QLabel("IDN: -")
        layout.addWidget(self.idn_label, stretch=1)

        parent_layout.addWidget(box)

    def create_acquisition_section(self, parent_layout):
        box = QGroupBox("Acquisition")
        layout = QHBoxLayout(box)

        self.run_btn = QPushButton("Run")
        self.run_btn.clicked.connect(self.run)
        self.run_btn.setEnabled(False)
        layout.addWidget(self.run_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop)
        self.stop_btn.setEnabled(False)
        layout.addWidget(self.stop_btn)

        layout.addWidget(QLabel("Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["SAMPLE", "PEAK", "HIRES"])
        self.mode_combo.currentTextChanged.connect(self.set_acquire_mode)
        self.mode_combo.setEnabled(False)
        layout.addWidget(self.mode_combo)

        layout.addWidget(QLabel("Stop After:"))
        self.stop_after_combo = QComboBox()
        self.stop_after_combo.addItems(["RUNSTOP", "SEQUENCE"])
        self.stop_after_combo.currentTextChanged.connect(self.set_stop_after)
        self.stop_after_combo.setEnabled(False)
        layout.addWidget(self.stop_after_combo)

        self.acq_state_label = QLabel("State: N/A")
        layout.addWidget(self.acq_state_label)

        self.num_acq_label = QLabel("Acquisitions: N/A")
        layout.addWidget(self.num_acq_label)

        self.update_acq_btn = QPushButton("Refresh")
        self.update_acq_btn.clicked.connect(self.update_acquire_info)
        self.update_acq_btn.setEnabled(False)
        layout.addWidget(self.update_acq_btn)

        parent_layout.addWidget(box)

    def create_trigger_section(self, parent_layout):
        box = QGroupBox("Trigger")
        layout = QHBoxLayout(box)

        layout.addWidget(QLabel("Type:"))
        self.trigger_type_combo = QComboBox()
        self.trigger_type_combo.addItems(["EDGE", "PULSE", "RUNT"])
        self.trigger_type_combo.currentTextChanged.connect(self.set_trigger_type)
        self.trigger_type_combo.setEnabled(False)
        layout.addWidget(self.trigger_type_combo)

        layout.addWidget(QLabel("Source:"))
        self.trigger_source_combo = QComboBox()
        self.trigger_source_combo.addItems(["CH1", "CH2", "CH3", "CH4", "MATH", "REF1", "REF2"])
        self.trigger_source_combo.setEnabled(False)
        layout.addWidget(self.trigger_source_combo)

        layout.addWidget(QLabel("Level (V):"))
        self.trigger_level = QDoubleSpinBox()
        self.trigger_level.setRange(-1000.0, 1000.0)
        self.trigger_level.setDecimals(4)
        self.trigger_level.setSingleStep(0.01)
        self.trigger_level.setEnabled(False)
        layout.addWidget(self.trigger_level)

        layout.addWidget(QLabel("Slope:"))
        self.trigger_slope_combo = QComboBox()
        self.trigger_slope_combo.addItems(["POS", "NEG"])
        self.trigger_slope_combo.setEnabled(False)
        layout.addWidget(self.trigger_slope_combo)

        layout.addWidget(QLabel("Coupling:"))
        self.trigger_coupling_combo = QComboBox()
        self.trigger_coupling_combo.addItems(["DC", "AC", "GND"])
        self.trigger_coupling_combo.setEnabled(False)
        layout.addWidget(self.trigger_coupling_combo)

        self.trigger_apply_btn = QPushButton("Apply")
        self.trigger_apply_btn.clicked.connect(self.apply_trigger)
        self.trigger_apply_btn.setEnabled(False)
        layout.addWidget(self.trigger_apply_btn)

        parent_layout.addWidget(box)

    def create_channel_section(self, parent_layout):
        box = QGroupBox("Channel")
        layout = QHBoxLayout(box)

        layout.addWidget(QLabel("Channel:"))
        self.channel_combo = QComboBox()
        self.channel_combo.addItems(["1", "2", "3", "4"])
        self.channel_combo.setEnabled(False)
        layout.addWidget(self.channel_combo)

        layout.addWidget(QLabel("Scale (V/div):"))
        self.channel_scale = QComboBox()
        self.channel_scale.addItems(["0.02", "0.05", "0.1", "0.2", "0.5", "1.0", "2.0", "5.0", "10.0", "20.0", "50.0"])
        layout.addWidget(self.channel_scale)

        self.set_scale_btn = QPushButton("Set Scale")
        self.set_scale_btn.clicked.connect(self.set_channel_scale)
        self.set_scale_btn.setEnabled(False)
        layout.addWidget(self.set_scale_btn)

        layout.addWidget(QLabel("Position:"))
        self.channel_position = QDoubleSpinBox()
        self.channel_position.setRange(-1000, 1000)
        self.channel_position.setDecimals(4)
        self.channel_position.setEnabled(False)
        layout.addWidget(self.channel_position)

        self.set_position_btn = QPushButton("Set Pos")
        self.set_position_btn.clicked.connect(self.set_channel_position)
        self.set_position_btn.setEnabled(False)
        layout.addWidget(self.set_position_btn)

        layout.addWidget(QLabel("Coupling:"))
        self.channel_coupling_combo = QComboBox()
        self.channel_coupling_combo.addItems(["DC", "AC", "GND"])
        self.channel_coupling_combo.setEnabled(False)
        layout.addWidget(self.channel_coupling_combo)

        self.set_coupling_btn = QPushButton("Set Coupling")
        self.set_coupling_btn.clicked.connect(self.set_channel_coupling)
        self.set_coupling_btn.setEnabled(False)
        layout.addWidget(self.set_coupling_btn)

        parent_layout.addWidget(box)

    def create_timebase_section(self, parent_layout):
        box = QGroupBox("Timebase")
        layout = QHBoxLayout(box)

        timebase_label = QLabel("Time per div:")
        timebase_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        timebase_label.setFont(QFont("Bondi Sans", 14))
        layout.addWidget(timebase_label)
        layout.setAlignment(timebase_label, Qt.AlignmentFlag.AlignCenter)

        self.timebase_items = {"2.00ns" : "2.0E-9", "4.00ns" : "4.0E-9", "10.0ns" : "10.0E-9", "20.0ns" : "20.0E-9", "40.0ns" : "40.0E-9", "100ns" : "100.0E-9", 
                                "200ns" :"200.0E-9", "400ns" : "400.0E-9", "1.00us" : "1.0E-6", "2.00us" : "2.0E-6", "4.00us" : "4.0E-6", "10.0us" : "10.0E-6",
                                "20.0us" : "20.0E-6", "40.0us" : "40.0E-6", "100us" : "100.0E-6", "200us" : "200.0E-6", "400us" : "400.0E-6", "1.00ms" : "1.0E-3",
                                "2.00ms" : "2.0E-3", "4.00ms" : "4.0E-3", "10.0ms" : "10.0E-3", "20.0ms" : "20.0E-3", "40.0ms" : "40.0E-3", "100ms" : "100.0E-3", 
                                "200ms" : "200.0E-3", "400ms" : "400.0E-3", "1.00s" : "1.0", "2.00s" : "2.0", "4.00s" : "4.0", "10.0s" : "10.0", "20.0s" : "20.0", 
                                "40.0s" : "40.0", "100s" : "100.0"}
        self.timebase = QComboBox()
        for key, value in self.timebase_items.items():
            self.timebase.addItem(key, value)

        self.timebase.setEnabled(False)
        layout.addWidget(self.timebase)

        self.set_horizontal_btn = QPushButton("Set Horizontal")
        self.set_horizontal_btn.clicked.connect(self.set_horizontal_time)
        self.set_horizontal_btn.setEnabled(False)
        layout.addWidget(self.set_horizontal_btn)

        records_label = QLabel("Record Length:")
        records_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        records_label.setFont(QFont("Bondi Sans", 14))
        layout.addWidget(records_label)
        layout.setAlignment(records_label, Qt.AlignmentFlag.AlignCenter)
        self.num_of_records = QComboBox()
        self.num_of_records.addItems(["2000", "20000", "200000", "2000000", "20000000"])
        self.num_of_records.setEnabled(False)
        layout.addWidget(self.num_of_records)

        self.set_records_btn = QPushButton("Set Record Length")
        self.set_records_btn.clicked.connect(self.set_record_num)
        self.set_records_btn.setEnabled(False)
        layout.addWidget(self.set_records_btn)

        parent_layout.addWidget(box)

        


    def create_waveform_section(self, parent_layout):
        box = QGroupBox("Waveform")
        layout = QHBoxLayout(box)

        layout.addWidget(QLabel("Source:"))
        self.waveform_source = QComboBox()
        self.waveform_source.addItems(["CH1", "CH2", "CH3", "CH4", "MATH", "REF1", "REF2"])
        self.waveform_source.setEnabled(False)
        layout.addWidget(self.waveform_source)

        layout.addWidget(QLabel("Max Points:"))
        self.waveform_points = QSpinBox()
        self.waveform_points.setRange(1, 20000000)
        self.waveform_points.setValue(2000)
        self.waveform_points.setEnabled(False)
        layout.addWidget(self.waveform_points)

        self.fetch_waveform_btn = QPushButton("Fetch Waveform")
        self.fetch_waveform_btn.clicked.connect(self.fetch_waveform)
        self.fetch_waveform_btn.setEnabled(False)
        layout.addWidget(self.fetch_waveform_btn)

        self.waveform_status = QLabel("")
        layout.addWidget(self.waveform_status, stretch=1)

        parent_layout.addWidget(box)

    def create_tab_section(self, parent_layout):
        
        tabctrl = QTabWidget(self)

        self.tab1 = QWidget()
        tabctrl.addTab(self.tab1, "Raw SCPI")

        self.tab1_layout = QVBoxLayout()
        self.tab1.setLayout(self.tab1_layout)
        self.box1 = QGroupBox("Send Command")
        self.box1_layout = QVBoxLayout()

        self.box1_layout.addWidget(QLabel("Command:"))
        self.raw_command = QLineEdit()
        self.raw_command.setEnabled(False)
        self.box1_layout.addWidget(self.raw_command)

        self.send_cmd_btn = QPushButton("Send")
        self.send_cmd_btn.clicked.connect(self.send_raw_command)
        self.send_cmd_btn.setEnabled(False)
        self.box1_layout.addWidget(self.send_cmd_btn)

        self.box1.setLayout(self.box1_layout)
        self.tab1_layout.addWidget(self.box1)

        self.raw_output = QTextEdit()
        self.raw_output.setReadOnly(True)
        self.raw_output.setFont(QFont("Courier", 10))
        self.raw_output.setMinimumHeight(120)
        self.tab1_layout.addWidget(self.raw_output)

        
        self.tab2 = QWidget()
        tabctrl.addTab(self.tab2, "Waveform")

        self.tab2_layout = QVBoxLayout()
        self.tab2.setLayout(self.tab2_layout)
        self.box2 = QGroupBox("Scope")
        self.box2_layout = QVBoxLayout()

        self.wfm = pg.PlotWidget()
        self.box2_layout.addWidget(self.wfm)

        self.box2.setLayout(self.box2_layout)
        self.tab2_layout.addWidget(self.box2)
        
        self.tab3 = QWidget()
        tabctrl.addTab(self.tab3, "Measurements")
        self.measurements = {"Amplitude" : "AMP", "Area" : "ARE", "Burst" : "BUR", "Cycle Area" : "CAR", "Cycle Mean" : "CME",
                    "Cycle RMS" : "CRM", "Delay" : "DEL", "Fall" : "FALL", "Frequency" : "FREQ", "High" : "HIGH", "Low" : "LOW",
                    "Maximum" : "MAX", "Mean" : "MEAN", "Minimum" : "MIN", "Negative Duty" : "NDU", "Neg Edge Count" : "NEDGEC",
                    "Neg Overshoot" : "NOV", "Neg Pulse Count" : "NPULSEC", "Negative Width" : "NWI", "Positive Duty" : "PUD",
                    "Pos Edge Count" : "PDEGEC", "Period" : "PERI", "Phase" : "PHA", "Peak-to-Peak" : "PK2P", "Pos Overshoot" : "POV",
                    "Pos Pulse Count" : "PPULSEC", "Positive Width" : "PWI", "Rise" : "RIS", "RMS" : "RMS"}

        self.tab3_layout = QVBoxLayout()
        self.tab3.setLayout(self.tab3_layout)
        self.box3 = QGroupBox("Measurement Table")
        self.box3_layout = QVBoxLayout()

        self.meas_name = QComboBox()
        for key, value in self.measurements.items():
            self.meas_name.addItem(key, value)
        self.box3_layout.addWidget(self.meas_name)
        
        self.add_meas_tbl = QPushButton()
        self.add_meas_tbl.setText("Add to Table")
        self.add_meas_tbl.clicked.connect(self.add_meas_to_table)
        self.box3_layout.addWidget(self.add_meas_tbl)
        
        self.getmeas = QPushButton()
        self.getmeas.setText("MEASURE")
        self.getmeas.clicked.connect(self.get_immediate_measurement)
        self.box3_layout.addWidget(self.getmeas)
        self.meastbl = QTableWidget()
        self.meastbl.setColumnCount(2)
        self.meastbl.setRowCount(5)
        self.meastbl.setHorizontalHeaderLabels(["Measurement", "Value"])
        self.box3_layout.addWidget(self.meastbl)

        self.box3.setLayout(self.box3_layout)
        self.tab3_layout.addWidget(self.box3)
        self.meas_command = []

        parent_layout.addWidget(tabctrl)
    """ 
    def create_command_section(self, parent_layout):
        box = QGroupBox("Raw SCPI")
        layout = QVBoxLayout(box)

        row = QHBoxLayout()
        row.addWidget(QLabel("Command:"))
        self.raw_command = QLineEdit()
        self.raw_command.setEnabled(False)
        row.addWidget(self.raw_command)

        self.send_cmd_btn = QPushButton("Send")
        self.send_cmd_btn.clicked.connect(self.send_raw_command)
        self.send_cmd_btn.setEnabled(False)
        row.addWidget(self.send_cmd_btn)

        layout.addLayout(row)

        self.raw_output = QTextEdit()
        self.raw_output.setReadOnly(True)
        self.raw_output.setFont(QFont("Courier", 10))
        self.raw_output.setMinimumHeight(120)
        layout.addWidget(self.raw_output)

        parent_layout.addWidget(box)
    """
    def apply_styling(self):
        self.setStyleSheet(
            """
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
                padding: 5px 12px;
                border: 1px solid #cccccc;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e6e6e6;
            }
            QPushButton:pressed {
                background-color: #cccccc;
            }
            """
        )

    def set_controls_enabled(self, enabled: bool):
        """Enable or disable interactive controls after connect/disconnect."""
        for w in [
            self.run_btn,
            self.stop_btn,
            self.mode_combo,
            self.stop_after_combo,
            self.update_acq_btn,
            self.trigger_type_combo,
            self.trigger_source_combo,
            self.trigger_level,
            self.trigger_slope_combo,
            self.trigger_coupling_combo,
            self.trigger_apply_btn,
            self.channel_combo,
            self.channel_scale,
            self.set_scale_btn,
            self.channel_position,
            self.set_position_btn,
            self.channel_coupling_combo,
            self.set_coupling_btn,
            self.waveform_source,
            self.waveform_points,
            self.fetch_waveform_btn,
            self.raw_command,
            self.send_cmd_btn,
            self.timebase,
            self.set_horizontal_btn,
            self.num_of_records,
            self.set_records_btn
        ]:
            w.setEnabled(enabled)

    def pyfind_resources(self):
        """Discover VISA instruments and populate the resource combo."""
        try:
            rm = pyvisa.ResourceManager()
            resources = rm.list_resources()
            self.visa_combo.clear()
            for r in resources:
                self.visa_combo.addItem(r)
            if not resources:
                self.visa_combo.addItem("No resources found")
            self.status_bar.showMessage(f"Found {len(resources)} resources")
        except Exception as e:
            QMessageBox.critical(self, "VISA Error", f"Failed to list resources: {e}")

    def connect_instrument(self):
        """Connect to the scope."""
        resource = self.visa_combo.currentText().strip()
        if not resource or resource == "No resources found":
            QMessageBox.warning(self, "Connection", "Please select a valid VISA resource.")
            return

        try:
            self.scope = TektronixTBS2000(resource)
            self.idn_label.setText(f"IDN: {self.scope.idn}")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.set_controls_enabled(True)
            self.status_bar.showMessage("Connected")

            # update acquisition information
            self.update_acquire_info()

        except Exception as e:
            QMessageBox.critical(self, "Connection Error", str(e))
            self.status_bar.showMessage("Connection failed")
            self.scope = None

    def disconnect_instrument(self):
        """Disconnect from the scope."""
        if self.scope:
            try:
                self.scope.close()
            except Exception:
                pass

        self.scope = None
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.set_controls_enabled(False)
        self.idn_label.setText("IDN: -")
        self.status_bar.showMessage("Disconnected")

    def run(self):
        """Start acquisition."""
        if not self.scope:
            return
        try:
            self.scope.run()
            self.status_bar.showMessage("Acquiring")
            self.update_acquire_info()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def stop(self):
        """Stop acquisition."""
        if not self.scope:
            return
        try:
            self.scope.stop()
            self.status_bar.showMessage("Stopped")
            self.update_acquire_info()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_acquire_mode(self, mode: str):
        if not self.scope:
            return
        try:
            self.scope.set_acquire_mode(mode)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_stop_after(self, value: str):
        if not self.scope:
            return
        try:
            self.scope.set_stop_after(value)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def update_acquire_info(self):
        """Update acquisition state and counts."""
        if not self.scope:
            return
        try:
            state = self.scope.get_acquire_state()
            self.acq_state_label.setText(f"State: {state}")
            num = self.scope.get_num_acquisitions()
            self.num_acq_label.setText(f"Acquisitions: {num}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_trigger_type(self, trigger_type: str):
        if not self.scope:
            return
        try:
            self.scope.set_trigger_type(trigger_type)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def apply_trigger(self):
        """Apply trigger configuration."""
        if not self.scope:
            return
        try:
            self.scope.set_trigger_edge(
                source=self.trigger_source_combo.currentText(),
                level=self.trigger_level.value(),
                slope=self.trigger_slope_combo.currentText(),
                coupling=self.trigger_coupling_combo.currentText(),
            )
            self.status_bar.showMessage("Trigger configured")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_channel_scale(self):
        if not self.scope:
            return
        try:
            ch = int(self.channel_combo.currentText())
            self.scope.set_channel_scale(ch, self.channel_scale.currentText())
            self.status_bar.showMessage("Channel scale set")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_channel_position(self):
        if not self.scope:
            return
        try:
            ch = int(self.channel_combo.currentText())
            self.scope.set_channel_position(ch, self.channel_position.value())
            self.status_bar.showMessage("Channel position set")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_channel_coupling(self):
        if not self.scope:
            return
        try:
            ch = int(self.channel_combo.currentText())
            self.scope.set_channel_coupling(ch, self.channel_coupling_combo.currentText())
            self.status_bar.showMessage("Channel coupling set")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_horizontal_time(self):
        if not self.scope:
            return
        try:
            self.scope.set_horzontal_scale(self.timebase.itemData(self.timebase.currentIndex()))
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def set_record_num(self):
        if not self.scope:
            return
        try:
            self.scope.set_record_length(self.num_of_records.currentText())
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def fetch_waveform(self):
        """Fetch waveform data in a background thread."""
        if not self.scope:
            return
        source = self.waveform_source.currentText()
        max_points = self.waveform_points.value()

        self.waveform_status.setText("Fetching...")
        self.fetch_waveform_btn.setEnabled(False)

        self.waveform_thread = WaveformFetchThread(self.scope, source, max_points)
        self.waveform_thread.waveform_fetched.connect(self.on_waveform_fetched)
        self.waveform_thread.error_occurred.connect(self.on_waveform_error)
        self.waveform_thread.start()

    def on_waveform_fetched(self, data: list):
        self.waveform_status.setText(f"Fetched {len(data)} points")
        self.raw_output.append(f"Waveform ({len(data)} points): {data[:10]} ...")
        self.fetch_waveform_btn.setEnabled(True)
        self.wfm.clear()
        self.wfm.plot(data)       

    def on_waveform_error(self, error: str):
        QMessageBox.critical(self, "Waveform Error", error)
        self.waveform_status.setText("Error")
        self.fetch_waveform_btn.setEnabled(True)

    def add_meas_to_table(self):
        colText1 = QTableWidgetItem(str(self.meas_name.currentText()))
        rowcount = self.meastbl.rowCount()
        for row in range(rowcount):
            if self.meastbl.item(row, 0) is None:      
                self.meastbl.setItem(row,0, colText1)
                self.meas_command.append(self.meas_name.itemData(self.meas_name.currentIndex()))
                break

    def get_immediate_measurement(self):
        if not self.scope:
            return
        try:
            for index, value in enumerate(self.meas_command):
                self.scope.set_immediate_type(value)
                val = QTableWidgetItem(str(self.scope.get_immediate_measurement()))
                self.meastbl.setItem(index,1, val)

        except Exception as e:
            QMessageBox.critical(self, "Measurement Error", str(e))


    def send_raw_command(self):
        if not self.scope:
            return
        cmd = self.raw_command.text().strip()
        if not cmd:
            return
        try:
            if cmd.endswith("?"):
                response = self.scope.query(cmd)
                self.raw_output.append(f"> {cmd}\n< {response}\n")
            else:
                self.scope.write(cmd)
                self.raw_output.append(f"> {cmd}\n< OK\n")
        except Exception as e:
            QMessageBox.critical(self, "Command Error", str(e))


def main():
    app = QApplication(sys.argv)
    window = TektronixTBS2000GUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
