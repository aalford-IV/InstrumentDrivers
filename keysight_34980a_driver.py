"""
Python driver for Keysight 34980A Multifunction Switch/Measure Unit.

This driver provides a Python interface to control and acquire data from
the 34980A using SCPI commands over VISA. The 34980A supports various
plug-in modules for switching, measurement, and control functions.
"""

import pyvisa
import time
from typing import List, Optional, Union, Dict, Tuple


class Keysight34980A:
    """
    Python driver for Keysight 34980A Multifunction Switch/Measure Unit.

    The 34980A is a modular instrument that accepts various plug-in modules
    for switching, measurement, and control applications.
    """

    def __init__(self, resource_string: str):
        """
        Initialize the 34980A driver.

        Args:
            resource_string: VISA resource string (e.g., 'USB0::0x0957::0x1A07::MY12345678::INSTR')
        """
        self.rm = pyvisa.ResourceManager()
        self.instrument = self.rm.open_resource(resource_string)
        self.instrument.timeout = 15000  # 15 second timeout (34980A can be slower)
        self.instrument.read_termination = "\n"
        self.instrument.write_termination = "\n"

        # Identify the instrument
        idn = self.query("*IDN?")
        print(f"Connected to: {idn}")

        # Reset the instrument
        self.write("*RST")
        self.write("*CLS")

        # Get system information
        self._get_system_info()

    def _get_system_info(self) -> None:
        """Get and store system information."""
        try:
            # Get installed modules
            modules = self.query("SYST:MOD:IDN?")
            self.modules = modules.split(",") if modules else []
            print(f"Installed modules: {self.modules}")

            # Get channel information
            channels = self.query("SYST:CHAN:CAT?")
            self.available_channels = channels.split(",") if channels else []
            print(f"Available channels: {self.available_channels}")

        except Exception as e:
            print(f"Warning: Could not get system info: {e}")
            self.modules = []
            self.available_channels = []

    def write(self, command: str) -> None:
        """Send a command to the instrument."""
        self.instrument.write(command)

    def query(self, command: str) -> str:
        """Send a query and return the response."""
        return self.instrument.query(command).strip()

    def close(self) -> None:
        """Close the connection to the instrument."""
        self.instrument.close()
        self.rm.close()

    # System Commands
    def get_error(self) -> str:
        """
        Get the next error from the error queue.

        Returns:
            Error message string
        """
        return self.query("SYST:ERR?")

    def clear_errors(self) -> None:
        """Clear the error queue."""
        self.write("*CLS")

    def get_status(self) -> Dict[str, int]:
        """
        Get instrument status.

        Returns:
            Dictionary with status information
        """
        status = {}

        # Operation status
        status["operation"] = int(self.query("STAT:OPER?"))

        # Questionable status
        status["questionable"] = int(self.query("STAT:QUES?"))

        # Standard event status
        status["event"] = int(self.query("*ESR?"))

        return status

    # Measurement Configuration
    def configure_voltage_dc(
        self,
        channels: List[Union[int, str]],
        range_: Optional[float] = None,
        resolution: Optional[float] = None,
    ) -> None:
        """
        Configure channels for DC voltage measurement.

        Args:
            channels: List of channel numbers or names (e.g., [101, 102] or ['101', '102'])
            range_: Voltage range (0.1, 1, 10, 100, 300V) or None for auto
            resolution: Resolution in volts or None for default
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = "CONF:VOLT:DC"
        if range_ is not None:
            cmd += f" {range_}"
        if resolution is not None:
            cmd += f",{resolution}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_voltage_ac(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> None:
        """
        Configure channels for AC voltage measurement.

        Args:
            channels: List of channel numbers or names
            range_: Voltage range (0.1, 1, 10, 100, 300V) or None for auto
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = "CONF:VOLT:AC"
        if range_ is not None:
            cmd += f" {range_}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_current_dc(
        self,
        channels: List[Union[int, str]],
        range_: Optional[float] = None,
        resolution: Optional[float] = None,
    ) -> None:
        """
        Configure channels for DC current measurement.

        Args:
            channels: List of channel numbers or names
            range_: Current range (0.01, 0.1, 1, 3A) or None for auto
            resolution: Resolution in amps or None for default
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = "CONF:CURR:DC"
        if range_ is not None:
            cmd += f" {range_}"
        if resolution is not None:
            cmd += f",{resolution}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_current_ac(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> None:
        """
        Configure channels for AC current measurement.

        Args:
            channels: List of channel numbers or names
            range_: Current range (0.01, 0.1, 1, 3A) or None for auto
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = "CONF:CURR:AC"
        if range_ is not None:
            cmd += f" {range_}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_resistance(
        self,
        channels: List[Union[int, str]],
        range_: Optional[float] = None,
        resolution: Optional[float] = None,
        four_wire: bool = False,
    ) -> None:
        """
        Configure channels for resistance measurement.

        Args:
            channels: List of channel numbers or names
            range_: Resistance range or None for auto
            resolution: Resolution in ohms or None for default
            four_wire: True for 4-wire, False for 2-wire
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = f"CONF:{'FRES' if four_wire else 'RES'}"
        if range_ is not None:
            cmd += f" {range_}"
        if resolution is not None:
            cmd += f",{resolution}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_frequency(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> None:
        """
        Configure channels for frequency measurement.

        Args:
            channels: List of channel numbers or names
            range_: Expected frequency range or None for auto
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = "CONF:FREQ"
        if range_ is not None:
            cmd += f" {range_}"
        cmd += f" ({ch_list})"
        self.write(cmd)

    def configure_period(self, channels: List[Union[int, str]]) -> None:
        """
        Configure channels for period measurement.

        Args:
            channels: List of channel numbers or names
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"CONF:PER ({ch_list})")

    def configure_temperature(
        self, channels: List[Union[int, str]], probe_type: str = "TC", type_: str = "J"
    ) -> None:
        """
        Configure channels for temperature measurement.

        Args:
            channels: List of channel numbers or names
            probe_type: 'TC' (thermocouple), 'RTD', 'FRTD', 'THERM', 'FTHERM'
            type_: Type depending on probe (e.g., 'J', 'K' for TC)
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        cmd = f"CONF:TEMP:{probe_type} {type_} ({ch_list})"
        self.write(cmd)

    def configure_continuity(self, channels: List[Union[int, str]]) -> None:
        """
        Configure channels for continuity measurement.

        Args:
            channels: List of channel numbers or names
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"CONF:CONT ({ch_list})")

    def configure_diode(self, channels: List[Union[int, str]]) -> None:
        """
        Configure channels for diode measurement.

        Args:
            channels: List of channel numbers or names
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"CONF:DIOD ({ch_list})")

    # Measurement Execution
    def set_scan_list(self, channels: List[Union[int, str]]) -> None:
        """
        Set the scan list to the specified channels.

        Args:
            channels: List of channel numbers or names to scan
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"ROUT:SCAN ({ch_list})")

    def initiate_scan(self) -> None:
        """Initiate a scan."""
        self.write("INIT")

    def abort_scan(self) -> None:
        """Abort the current scan."""
        self.write("ABOR")

    def fetch_data(self) -> List[float]:
        """
        Fetch data from the last scan.

        Returns:
            List of measurement values
        """
        response = self.query("FETC?")
        return [float(x) for x in response.split(",")]

    def read_single(self) -> List[float]:
        """
        Perform a single measurement using current configuration.

        Returns:
            List of measurement values
        """
        response = self.query("READ?")
        return [float(x) for x in response.split(",")]

    # Convenience Measurement Methods
    def measure_voltage_dc(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> List[float]:
        """
        Measure DC voltage on specified channels.

        Args:
            channels: List of channel numbers or names
            range_: Voltage range or None for auto

        Returns:
            List of voltage measurements
        """
        self.configure_voltage_dc(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)  # Wait for measurement
        return self.fetch_data()

    def measure_voltage_ac(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> List[float]:
        """
        Measure AC voltage on specified channels.

        Args:
            channels: List of channel numbers or names
            range_: Voltage range or None for auto

        Returns:
            List of voltage measurements
        """
        self.configure_voltage_ac(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_current_dc(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> List[float]:
        """
        Measure DC current on specified channels.

        Args:
            channels: List of channel numbers or names
            range_: Current range or None for auto

        Returns:
            List of current measurements
        """
        self.configure_current_dc(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_resistance(
        self,
        channels: List[Union[int, str]],
        range_: Optional[float] = None,
        four_wire: bool = False,
    ) -> List[float]:
        """
        Measure resistance on specified channels.

        Args:
            channels: List of channel numbers or names
            range_: Resistance range or None for auto
            four_wire: True for 4-wire measurement

        Returns:
            List of resistance measurements
        """
        self.configure_resistance(channels, range_, four_wire=four_wire)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_frequency(
        self, channels: List[Union[int, str]], range_: Optional[float] = None
    ) -> List[float]:
        """
        Measure frequency on specified channels.

        Args:
            channels: List of channel numbers or names
            range_: Expected frequency range or None for auto

        Returns:
            List of frequency measurements
        """
        self.configure_frequency(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_temperature(
        self, channels: List[Union[int, str]], probe_type: str = "TC", type_: str = "J"
    ) -> List[float]:
        """
        Measure temperature on specified channels.

        Args:
            channels: List of channel numbers or names
            probe_type: Probe type
            type_: Sensor type

        Returns:
            List of temperature measurements
        """
        self.configure_temperature(channels, probe_type, type_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    # Switching/Routing Commands
    def close_channel(self, channel: Union[int, str]) -> None:
        """
        Close a channel (connect it).

        Args:
            channel: Channel number or name
        """
        self.write(f"ROUT:CLOS (@{channel})")

    def open_channel(self, channel: Union[int, str]) -> None:
        """
        Open a channel (disconnect it).

        Args:
            channel: Channel number or name
        """
        self.write(f"ROUT:OPEN (@{channel})")

    def close_channels(self, channels: List[Union[int, str]]) -> None:
        """
        Close multiple channels.

        Args:
            channels: List of channel numbers or names
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"ROUT:CLOS ({ch_list})")

    def open_channels(self, channels: List[Union[int, str]]) -> None:
        """
        Open multiple channels.

        Args:
            channels: List of channel numbers or names
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        self.write(f"ROUT:OPEN ({ch_list})")

    def open_all_channels(self) -> None:
        """Open all channels."""
        self.write("ROUT:OPEN:ALL")

    def get_channel_state(self, channel: Union[int, str]) -> bool:
        """
        Get the state of a channel.

        Args:
            channel: Channel number or name

        Returns:
            True if channel is closed, False if open
        """
        response = self.query(f"ROUT:CLOS? (@{channel})")
        return response == "1"

    def get_channel_states(self, channels: List[Union[int, str]]) -> List[bool]:
        """
        Get the states of multiple channels.

        Args:
            channels: List of channel numbers or names

        Returns:
            List of boolean values (True = closed, False = open)
        """
        ch_list = ",".join(f"@{ch}" for ch in channels)
        response = self.query(f"ROUT:CLOS? ({ch_list})")
        return [x == "1" for x in response.split(",")]

    # Triggering
    def set_trigger_source(self, source: str) -> None:
        """
        Set the trigger source.

        Args:
            source: 'IMM' (immediate), 'BUS', 'EXT', 'TIM' (timer)
        """
        self.write(f"TRIG:SOUR {source}")

    def set_trigger_count(self, count: int) -> None:
        """
        Set the trigger count.

        Args:
            count: Number of triggers (1-50000)
        """
        self.write(f"TRIG:COUN {count}")

    def set_trigger_timer(self, interval: float) -> None:
        """
        Set the trigger timer interval.

        Args:
            interval: Timer interval in seconds (0.001-3600)
        """
        self.write(f"TRIG:TIM {interval}")

    # Memory/Save/Recall
    def save_configuration(self, location: int) -> None:
        """
        Save current configuration to memory.

        Args:
            location: Memory location (1-4)
        """
        self.write(f"*SAV {location}")

    def recall_configuration(self, location: int) -> None:
        """
        Recall configuration from memory.

        Args:
            location: Memory location (1-4)
        """
        self.write(f"*RCL {location}")

    # Utility Methods
    def wait_for_operation_complete(self, timeout: float = 10.0) -> None:
        """
        Wait for operation to complete.

        Args:
            timeout: Maximum time to wait in seconds
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            if int(self.query("*OPC?")) == 1:
                return
            time.sleep(0.1)
        raise TimeoutError("Operation did not complete within timeout")

    def get_module_info(self) -> List[str]:
        """
        Get information about installed modules.

        Returns:
            List of module identification strings
        """
        return self.modules.copy()

    def get_available_channels(self) -> List[str]:
        """
        Get list of available channels.

        Returns:
            List of available channel names
        """
        return self.available_channels.copy()

    def self_test(self) -> bool:
        """
        Perform instrument self-test.

        Returns:
            True if self-test passed, False otherwise
        """
        result = int(self.query("*TST?"))
        return result == 0

    def reset(self) -> None:
        """Reset the instrument to factory defaults."""
        self.write("*RST")

    def preset(self) -> None:
        """Preset the instrument to known state."""
        self.write("SYST:PRES")


# Example usage
def example_usage():
    """Example of how to use the 34980A driver."""

    # Connect to the instrument
    instr = Keysight34980A("USB0::0x0957::0x1A07::MY12345678::INSTR")

    try:
        # Check installed modules
        modules = instr.get_module_info()
        print(f"Installed modules: {modules}")

        # Measure DC voltage on channels 101 and 102
        voltages = instr.measure_voltage_dc([101, 102])
        print(f"DC Voltages: {voltages}")

        # Close some channels for switching
        instr.close_channels([101, 102])
        print("Channels 101 and 102 closed")

        # Measure resistance
        resistances = instr.measure_resistance([103, 104], four_wire=True)
        print(f"4-wire Resistance: {resistances}")

        # Open all channels
        instr.open_all_channels()
        print("All channels opened")

    finally:
        instr.close()


if __name__ == "__main__":
    example_usage()
