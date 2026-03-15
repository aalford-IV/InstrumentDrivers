"""
Python driver for GW Instek GPD-X303S Series Programmable Power Supply.

This driver provides a Python interface to control and monitor
GW Instek GPD-X303S series programmable DC power supplies.
"""

import serial
import time
from typing import Optional, Tuple, List


class GPDX303S:
    """
    Python driver for GW Instek GPD-X303S Series Programmable Power Supply.
    """

    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0):
        """
        Initialize the GPDX303S driver.

        Args:
            port: Serial port (e.g., 'COM1', '/dev/ttyUSB0')
            baudrate: Baud rate (9600, 57600, or 115200)
            timeout: Serial timeout in seconds (default: 1.0)
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial: Optional[serial.Serial] = None
        self.num_channels = 2  # Default for GPD-2303S

    def connect(self) -> bool:
        """
        Connect to the power supply.

        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout
            )
            time.sleep(0.1)  # Allow time for connection to establish

            # Test connection by reading identification
            ident = self.get_identification()
            if ident and 'GPD' in ident.upper():
                print(f"Connected to: {ident}")
                # Determine number of channels from model
                if 'GPD-2303S' in ident:
                    self.num_channels = 2
                elif 'GPD-3303S' in ident:
                    self.num_channels = 3
                elif 'GPD-4303S' in ident:
                    self.num_channels = 4
                return True
            else:
                print("Failed to identify GPD-X303S device")
                return False

        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from the power supply."""
        if self.serial and self.serial.is_open:
            self.serial.close()
        self.serial = None

    def _send_command(self, command: str) -> None:
        """Send a command to the power supply."""
        if not self.serial or not self.serial.is_open:
            raise ConnectionError("Not connected to power supply")

        # Commands end with \r\n
        full_command = command + '\r\n'
        self.serial.write(full_command.encode('ascii'))
        time.sleep(0.05)  # Small delay for command processing

    def _query(self, command: str) -> str:
        """Send a query and return the response."""
        if not self.serial or not self.serial.is_open:
            raise ConnectionError("Not connected to power supply")

        self._send_command(command)
        time.sleep(0.1)  # Wait for response

        response = self.serial.readline().decode('ascii').strip()
        return response

    def get_identification(self) -> str:
        """
        Get device identification string.

        Returns:
            Identification string or empty string if failed
        """
        try:
            return self._query('*IDN?')
        except:
            return ""

    def set_voltage(self, voltage: float, channel: int = 1) -> None:
        """
        Set the output voltage.

        Args:
            voltage: Voltage in volts
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"VSET{channel}:{voltage:.3f}"
        self._send_command(command)

    def set_current(self, current: float, channel: int = 1) -> None:
        """
        Set the current limit.

        Args:
            current: Current in amps
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"ISET{channel}:{current:.3f}"
        self._send_command(command)

    def get_voltage(self, channel: int = 1) -> float:
        """
        Get the actual output voltage.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            Output voltage in volts
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        response = self._query(f"VOUT{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_current(self, channel: int = 1) -> float:
        """
        Get the actual output current.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            Output current in amps
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        response = self._query(f"IOUT{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_voltage_setting(self, channel: int = 1) -> float:
        """
        Get the voltage setting.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            Voltage setting in volts
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        response = self._query(f"VSET{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_current_setting(self, channel: int = 1) -> float:
        """
        Get the current limit setting.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            Current limit setting in amps
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        response = self._query(f"ISET{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def output_on(self, channel: int = 1) -> None:
        """
        Turn the output on.

        Args:
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"OUT{channel}"
        self._send_command(command)

    def output_off(self, channel: int = 1) -> None:
        """
        Turn the output off.

        Args:
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"OUT{channel}"
        self._send_command(command)

    def get_output_status(self, channel: int = 1) -> bool:
        """
        Get the output status.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            True if output is on, False if off
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        response = self._query(f"STATUS?")
        try:
            # Parse status - this may vary by model
            # For now, assume simple on/off status
            return 'ON' in response.upper()
        except:
            return False

    def get_status(self) -> dict:
        """
        Get comprehensive status information.

        Returns:
            Dictionary with status information for all channels
        """
        status = {}

        try:
            response = self._query("STATUS?")
            # Parse status response - format may vary
            status['raw_status'] = response

            # Get status for each channel
            for ch in range(1, self.num_channels + 1):
                ch_status = {}
                ch_status['voltage'] = self.get_voltage(ch)
                ch_status['current'] = self.get_current(ch)
                ch_status['voltage_setting'] = self.get_voltage_setting(ch)
                ch_status['current_setting'] = self.get_current_setting(ch)
                ch_status['output_on'] = self.get_output_status(ch)
                status[f'ch{ch}'] = ch_status

        except Exception as e:
            status['error'] = str(e)

        return status

    def set_over_voltage_protection(self, voltage: float, channel: int = 1) -> None:
        """
        Set over-voltage protection.

        Args:
            voltage: OVP voltage in volts
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"OVP{channel}:{voltage:.3f}"
        self._send_command(command)

    def set_over_current_protection(self, current: float, channel: int = 1) -> None:
        """
        Set over-current protection.

        Args:
            current: OCP current in amps
            channel: Channel number (1-4 depending on model)
        """
        if channel < 1 or channel > self.num_channels:
            raise ValueError(f"Invalid channel {channel}. Valid range: 1-{self.num_channels}")

        command = f"OCP{channel}:{current:.3f}"
        self._send_command(command)

    def get_measurements(self, channel: int = 1) -> Tuple[float, float]:
        """
        Get both voltage and current measurements.

        Args:
            channel: Channel number (1-4 depending on model)

        Returns:
            Tuple of (voltage, current)
        """
        voltage = self.get_voltage(channel)
        current = self.get_current(channel)
        return voltage, current

    def set_beep(self, enabled: bool) -> None:
        """
        Enable or disable the beep sound.

        Args:
            enabled: True to enable beep, False to disable
        """
        command = "BEEP1" if enabled else "BEEP0"
        self._send_command(command)

    def set_lock(self, enabled: bool) -> None:
        """
        Lock or unlock the front panel.

        Args:
            enabled: True to lock panel, False to unlock
        """
        command = "LOCK1" if enabled else "LOCK0"
        self._send_command(command)

    def save_settings(self, memory: int = 1) -> None:
        """
        Save current settings to memory.

        Args:
            memory: Memory slot (1-4 typically)
        """
        command = f"SAV{memory}"
        self._send_command(command)

    def recall_settings(self, memory: int = 1) -> None:
        """
        Recall settings from memory.

        Args:
            memory: Memory slot (1-4 typically)
        """
        command = f"RCL{memory}"
        self._send_command(command)

    def set_tracking_series(self) -> None:
        """
        Set channels to tracking series mode (CH1/CH2 only).
        """
        if self.num_channels < 2:
            raise ValueError("Tracking series requires at least 2 channels")

        command = "TRACK:SERIES"
        self._send_command(command)

    def set_tracking_parallel(self) -> None:
        """
        Set channels to tracking parallel mode (CH1/CH2 only).
        """
        if self.num_channels < 2:
            raise ValueError("Tracking parallel requires at least 2 channels")

        command = "TRACK:PARALLEL"
        self._send_command(command)

    def set_independent_mode(self) -> None:
        """
        Set channels to independent mode.
        """
        command = "TRACK:INDEPENDENT"
        self._send_command(command)

    def get_all_measurements(self) -> List[Tuple[float, float]]:
        """
        Get measurements for all channels.

        Returns:
            List of (voltage, current) tuples for each channel
        """
        measurements = []
        for ch in range(1, self.num_channels + 1):
            measurements.append(self.get_measurements(ch))
        return measurements


# Example usage
if __name__ == '__main__':
    # Example: Connect to GPD-X303S on COM1
    ps = GPDX303S('COM1')

    if ps.connect():
        print(f"Connected to {ps.num_channels}-channel power supply")

        # Set voltage to 12V and current limit to 1A on channel 1
        ps.set_voltage(12.0, 1)
        ps.set_current(1.0, 1)

        # Turn output on
        ps.output_on(1)

        # Read measurements
        voltage, current = ps.get_measurements(1)
        print(f"CH1 Output: {voltage:.3f}V, {current:.3f}A")

        # Get all channel measurements
        all_measurements = ps.get_all_measurements()
        for i, (v, c) in enumerate(all_measurements, 1):
            print(f"CH{i}: {v:.3f}V, {c:.3f}A")

        ps.output_off(1)
        ps.disconnect()
    else:
        print("Failed to connect to power supply")