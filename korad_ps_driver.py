"""
Python driver for Korad KD3000/6000 Series Programmable Power Supply.

This driver provides a Python interface to control and monitor
Korad KD3000/6000 series programmable DC power supplies.
"""

import serial
import time
from typing import Optional, Tuple


class KoradPS:
    """
    Python driver for Korad KD3000/6000 Series Programmable Power Supply.
    """

    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0):
        """
        Initialize the KoradPS driver.

        Args:
            port: Serial port (e.g., 'COM1', '/dev/ttyUSB0')
            baudrate: Baud rate for serial communication (default: 9600)
            timeout: Serial timeout in seconds (default: 1.0)
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial: Optional[serial.Serial] = None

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
                timeout=self.timeout,
            )
            time.sleep(0.1)  # Allow time for connection to establish

            # Test connection by reading identification
            ident = self.get_identification()
            if ident:
                print(f"Connected to: {ident}")
                return True, ident
            else:
                print("Failed to identify device")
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

        # Korad commands end with \r\n
        full_command = command + "\r\n"
        self.serial.write(full_command.encode("ascii"))
        time.sleep(0.05)  # Small delay for command processing

    def _query(self, command: str) -> str:
        """Send a query and return the response."""
        if not self.serial or not self.serial.is_open:
            raise ConnectionError("Not connected to power supply")

        self._send_command(command)
        time.sleep(0.1)  # Wait for response

        if command == "STATUS?":
            response = self.serial.readline().hex()
        else:
            response = self.serial.readline().decode("ascii").strip()
        return response

    def get_identification(self) -> str:
        """
        Get device identification string.

        Returns:
            Identification string or empty string if failed
        """
        try:
            return self._query("*IDN?")
        except:
            return ""

    def set_voltage(self, voltage: float, channel: int = 1) -> None:
        """
        Set the output voltage.

        Args:
            voltage: Voltage in volts
            channel: Channel number (1 for single channel devices)
        """
        command = f"VSET{channel}:{voltage:.3f}"
        self._send_command(command)

    def set_current(self, current: float, channel: int = 1) -> None:
        """
        Set the current limit.

        Args:
            current: Current in amps
            channel: Channel number (1 for single channel devices)
        """
        command = f"ISET{channel}:{current:.3f}"
        self._send_command(command)

    def get_voltage(self, channel: int = 1) -> float:
        """
        Get the actual output voltage.

        Args:
            channel: Channel number (1 for single channel devices)

        Returns:
            Output voltage in volts
        """
        response = self._query(f"VOUT{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_current(self, channel: int = 1) -> float:
        """
        Get the actual output current.

        Args:
            channel: Channel number (1 for single channel devices)

        Returns:
            Output current in amps
        """
        response = self._query(f"IOUT{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_voltage_setting(self, channel: int = 1) -> float:
        """
        Get the voltage setting.

        Args:
            channel: Channel number (1 for single channel devices)

        Returns:
            Voltage setting in volts
        """
        response = self._query(f"VSET{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def get_current_setting(self, channel: int = 1) -> float:
        """
        Get the current limit setting.

        Args:
            channel: Channel number (1 for single channel devices)

        Returns:
            Current limit setting in amps
        """
        response = self._query(f"ISET{channel}?")
        try:
            return float(response)
        except ValueError:
            return 0.0

    def output_on(self, channel: int = 1) -> None:
        """
        Turn the output on.

        Args:
            channel: Channel number (1 for single channel devices)
        """
        command = f"OUT{channel}"
        self._send_command(command)

    def output_off(self, channel: int = 0) -> None:
        """
        Turn the output off.

        Args:
            channel: Channel number (1 for single channel devices)
        """
        command = f"OUT{channel}"
        self._send_command(command)

    def get_output_status(self, channel: int = 1) -> bool:
        """
        Get the output status.

        Args:
            channel: Channel number (1 for single channel devices)

        Returns:
            True if output is on, False if off
        """
        response = self._query(f"STATUS?")
        try:
            # Parse status byte - bit 0 indicates output status
            status = int(response, 16) if response.startswith("0x") else int(response)
            return bool(status & 0x01)
        except ValueError:
            return False

    def get_status(self) -> dict:
        """
        Get comprehensive status information.

        Returns:
            Dictionary with status information
        """
        status = {}

        try:
            response = self._query("STATUS?")
            statusbyte = bytes.fromhex(response)
            statusnum = int(statusbyte[0])
            #status_code = (
                #int(response, 16) if response.startswith("0x") else int(response)
            #)
            bitvalue_mode = bool(statusnum & (1<<0))
            bitvalue_out = bool(statusnum & (1<<6))

            status["mode_cc"] = not bitvalue_mode # Constant Voltage mode
            status["mode_cv"] = bitvalue_mode  # Constant Current mode
            status["output_on"] = bitvalue_out  
            #status["tracking_on"] = bool(status_code & 0x08)
            #status["beep_on"] = bool(status_code & 0x10)
            #status["lock_on"] = bool(status_code & 0x20)
            #status["output_protection"] = bool(status_code & 0x40)

        except:
            status["error"] = "Failed to read status"

        return status

    def set_over_voltage_protection(self, voltage: float, channel: int = 1) -> None:
        """
        Set over-voltage protection.

        Args:
            voltage: OVP voltage in volts
            channel: Channel number (1 for single channel devices)
        """
        command = f"OVP{channel}:{voltage:.3f}"
        self._send_command(command)

    def set_over_current_protection(self, current: float, channel: int = 1) -> None:
        """
        Set over-current protection.

        Args:
            current: OCP current in amps
            channel: Channel number (1 for single channel devices)
        """
        command = f"OCP{channel}:{current:.3f}"
        self._send_command(command)

    def get_measurements(self, channel: int = 1) -> Tuple[float, float]:
        """
        Get both voltage and current measurements.

        Args:
            channel: Channel number (1 for single channel devices)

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
            memory: Memory slot (1-5 typically)
        """
        command = f"SAV{memory}"
        self._send_command(command)

    def recall_settings(self, memory: int = 1) -> None:
        """
        Recall settings from memory.

        Args:
            memory: Memory slot (1-5 typically)
        """
        command = f"RCL{memory}"
        self._send_command(command)


# Example usage
if __name__ == "__main__":
    # Example: Connect to Korad PS on COM1
    ps = KoradPS("COM1")

    if ps.connect():
        # Set voltage to 12V and current limit to 1A
        ps.set_voltage(12.0)
        ps.set_current(1.0)

        # Turn output on
        ps.output_on()

        # Read measurements
        voltage, current = ps.get_measurements()
        print(f"Output: {voltage:.3f}V, {current:.3f}A")

        # Turn output off
        ps.output_off()

        ps.disconnect()
    else:
        print("Failed to connect to power supply")
