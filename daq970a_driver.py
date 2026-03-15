"""
Python driver for Keysight DAQ970A/DAQ973A Data Acquisition System.

This driver provides a Python interface to control and acquire data from
the DAQ970A/DAQ973A using SCPI commands over VISA.
"""

import pyvisa
import time
from typing import List, Optional, Union


class DAQ970A:
    """
    Python driver for Keysight DAQ970A/DAQ973A Data Acquisition System.
    """

    def __init__(self, resource_string: str):
        """
        Initialize the DAQ970A driver.

        Args:
            resource_string: VISA resource string (e.g., 'USB0::0x2A8D::0x5001::MY12345678::INSTR')
        """
        self.rm = pyvisa.ResourceManager()
        self.instrument = self.rm.open_resource(resource_string)
        self.instrument.timeout = 10000  # 10 second timeout
        self.instrument.read_termination = '\n'
        self.instrument.write_termination = '\n'

        # Identify the instrument
        idn = self.query('*IDN?')
        print(f"Connected to: {idn}")

        # Reset the instrument
        self.write('*RST')
        self.write('*CLS')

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

    def configure_voltage_dc(self, channels: List[int], range_: Optional[float] = None,
                           resolution: Optional[float] = None) -> None:
        """
        Configure channels for DC voltage measurement.

        Args:
            channels: List of channel numbers
            range_: Voltage range (100mV, 1V, 10V, 100V, 300V) or None for auto
            resolution: Resolution in PLC or None for default
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        cmd = f'CONF:VOLT:DC'
        if range_ is not None:
            cmd += f' {range_}'
        if resolution is not None:
            cmd += f',{resolution}'
        cmd += f' ({ch_list})'
        self.write(cmd)

    def configure_voltage_ac(self, channels: List[int], range_: Optional[float] = None) -> None:
        """
        Configure channels for AC voltage measurement.

        Args:
            channels: List of channel numbers
            range_: Voltage range (100mV, 1V, 10V, 100V, 300V) or None for auto
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        cmd = f'CONF:VOLT:AC'
        if range_ is not None:
            cmd += f' {range_}'
        cmd += f' ({ch_list})'
        self.write(cmd)

    def configure_current_dc(self, channels: List[int], range_: Optional[float] = None,
                           resolution: Optional[float] = None) -> None:
        """
        Configure channels for DC current measurement.

        Args:
            channels: List of channel numbers
            range_: Current range (10uA, 100uA, 1mA, 10mA, 100mA, 1A, 3A) or None for auto
            resolution: Resolution in PLC or None for default
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        cmd = f'CONF:CURR:DC'
        if range_ is not None:
            cmd += f' {range_}'
        if resolution is not None:
            cmd += f',{resolution}'
        cmd += f' ({ch_list})'
        self.write(cmd)

    def configure_resistance(self, channels: List[int], range_: Optional[float] = None,
                           resolution: Optional[float] = None, four_wire: bool = False) -> None:
        """
        Configure channels for resistance measurement.

        Args:
            channels: List of channel numbers
            range_: Resistance range or None for auto
            resolution: Resolution in PLC or None for default
            four_wire: True for 4-wire, False for 2-wire
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        cmd = f'CONF:{"FRES" if four_wire else "RES"}'
        if range_ is not None:
            cmd += f' {range_}'
        if resolution is not None:
            cmd += f',{resolution}'
        cmd += f' ({ch_list})'
        self.write(cmd)

    def configure_temperature(self, channels: List[int], probe_type: str = 'TC',
                            type_: str = 'J') -> None:
        """
        Configure channels for temperature measurement.

        Args:
            channels: List of channel numbers
            probe_type: 'TC' (thermocouple), 'RTD', 'FRTD', 'THERM', 'FTHERM'
            type_: Type depending on probe (e.g., 'J', 'K' for TC)
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        cmd = f'CONF:TEMP:{probe_type} {type_} ({ch_list})'
        self.write(cmd)

    def set_scan_list(self, channels: List[int]) -> None:
        """
        Set the scan list to the specified channels.

        Args:
            channels: List of channel numbers to scan
        """
        ch_list = ','.join(f'@{ch}' for ch in channels)
        self.write(f'ROUT:SCAN ({ch_list})')

    def initiate_scan(self) -> None:
        """Initiate a scan."""
        self.write('INIT')

    def fetch_data(self) -> List[float]:
        """
        Fetch data from the last scan.

        Returns:
            List of measurement values
        """
        response = self.query('FETC?')
        return [float(x) for x in response.split(',')]

    def read_single(self) -> List[float]:
        """
        Perform a single measurement using current configuration.

        Returns:
            List of measurement values
        """
        response = self.query('READ?')
        return [float(x) for x in response.split(',')]

    def measure_voltage_dc(self, channels: List[int], range_: Optional[float] = None) -> List[float]:
        """
        Measure DC voltage on specified channels.

        Args:
            channels: List of channel numbers
            range_: Voltage range or None for auto

        Returns:
            List of voltage measurements
        """
        self.configure_voltage_dc(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)  # Wait for measurement
        return self.fetch_data()

    def measure_voltage_ac(self, channels: List[int], range_: Optional[float] = None) -> List[float]:
        """
        Measure AC voltage on specified channels.

        Args:
            channels: List of channel numbers
            range_: Voltage range or None for auto

        Returns:
            List of voltage measurements
        """
        self.configure_voltage_ac(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_current_dc(self, channels: List[int], range_: Optional[float] = None) -> List[float]:
        """
        Measure DC current on specified channels.

        Args:
            channels: List of channel numbers
            range_: Current range or None for auto

        Returns:
            List of current measurements
        """
        self.configure_current_dc(channels, range_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()

    def measure_resistance(self, channels: List[int], range_: Optional[float] = None,
                         four_wire: bool = False) -> List[float]:
        """
        Measure resistance on specified channels.

        Args:
            channels: List of channel numbers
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

    def measure_temperature(self, channels: List[int], probe_type: str = 'TC',
                          type_: str = 'J') -> List[float]:
        """
        Measure temperature on specified channels.

        Args:
            channels: List of channel numbers
            probe_type: Probe type
            type_: Specific type

        Returns:
            List of temperature measurements in Celsius
        """
        self.configure_temperature(channels, probe_type, type_)
        self.set_scan_list(channels)
        self.initiate_scan()
        time.sleep(0.1)
        return self.fetch_data()


# Example usage
if __name__ == '__main__':
    # Example: Connect to DAQ970A via USB
    # daq = DAQ970A('USB0::0x2A8D::0x5001::MY12345678::INSTR')

    # Measure DC voltage on channels 101 and 102
    # voltages = daq.measure_voltage_dc([101, 102])
    # print(f"Voltages: {voltages}")

    # daq.close()

    print("DAQ970A driver loaded. Uncomment example code to test.")