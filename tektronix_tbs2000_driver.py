"""Python driver for Tektronix TBS2000 / TBS2000B oscilloscopes.

This driver provides a small, convenient wrapper around the SCPI command set
exposed by the TBS2000/TBS2000B series instruments via USBTMC/VISA.

The commands implemented herein are based on the Tektronix TBS2000/TBS2000B
Programmer's Manual (TBS2000-TBS2000B-Programmer-077114903).

This driver is intentionally lightweight and provides convenience helpers for
common tasks, while still allowing the user to send arbitrary SCPI commands via
`write()` and `query()`.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

import pyvisa
from pyvisa.errors import VisaIOError


class TektronixTBS2000:
    """Python driver for Tektronix TBS2000 / TBS2000B oscilloscopes."""

    def __init__(
        self,
        resource_string: str,
        timeout: int = 5000,
        reset: bool = True,
        clear: bool = True,
        backend: Optional[str] = None,
    ):
        """Create a driver instance and connect to the instrument.

        Args:
            resource_string: VISA resource string (e.g. "USB0::0x0699::0x0363::C010101::INSTR")
            timeout: VISA timeout in milliseconds (default: 5000)
            reset: If True, reset the instrument using *RST after opening.
            clear: If True, clear the status using *CLS after opening.
            backend: Optional pyvisa backend string (e.g. "@py"). If None, the
                default VISA library is used if available.
        """
        # Create a VISA resource manager. If a system VISA library is not found,
        # fall back to the pure-python backend (pyvisa-py) if available.
        try:
            if backend:
                self.rm = pyvisa.ResourceManager(backend)
            else:
                self.rm = pyvisa.ResourceManager()
        except VisaIOError as e:
            # VI_ERROR_LIBRARY_NFOUND indicates no VISA library (e.g. NI-VISA) is
            # available on the system.
            if hasattr(e, "error_code") and e.error_code == -1073807202:
                self.rm = pyvisa.ResourceManager()
                print(
                    "Warning: VISA library not found. Falling back to pyvisa-py (@py) backend."
                )
            else:
                raise

        self.instrument = self.rm.open_resource(resource_string)
        self.instrument.timeout = timeout
        self.instrument.write_termination = "\n" # type: ignore
        self.instrument.read_termination = "\n" # type: ignore

        # Attempt to identify the instrument early (helps validate the connection)
        self.idn: str = ""
        try:
            self.idn = self.query("*IDN?")
        except Exception:
            # Some instruments might not respond immediately to IDN? after open.
            pass

        if clear:
            try:
                self.clear()
            except Exception:
                pass

        if reset:
            try:
                self.reset()
            except Exception:
                pass

    def write(self, command: str) -> None:
        """Send a SCPI command to the instrument."""
        self.instrument.write(command) # type: ignore

    def query(self, command: str) -> str:
        """Send a SCPI query and return the stripped response."""
        return self.instrument.query(command).strip() # type: ignore

    def close(self) -> None:
        """Close the instrument and release VISA resources."""
        try:
            self.instrument.close()
        except Exception:
            pass
        try:
            self.rm.close()
        except Exception:
            pass

    # Basic / Common Commands
    # -----------------------

    def idn_query(self) -> str:
        """Query the instrument identification string."""
        return self.query("*IDN?")

    def reset(self) -> None:
        """Reset the instrument to factory default settings."""
        self.write("*RST")

    def clear(self) -> None:
        """Clear the instrument status and error queues."""
        self.write("*CLS")

    def opc(self, timeout_ms: Optional[int] = None) -> None:
        """Wait for the instrument to complete pending operations."""
        # *OPC? returns "1" when complete
        if timeout_ms is not None:
            old_timeout = self.instrument.timeout
            self.instrument.timeout = timeout_ms
            try:
                self.query("*OPC?")
            finally:
                self.instrument.timeout = old_timeout
        else:
            self.query("*OPC?")

    def get_error(self) -> str:
        """Get the next error from the instrument error queue."""
        return self.query("SYST:ERR?")

    # Acquisition / Run/Stop
    # ----------------------

    def run(self) -> None:
        """Put the scope into run (acquire) mode."""
        self.write("ACQuire:STATE 1")

    def stop(self) -> None:
        """Stop acquisition."""
        self.write("ACQuire:STATE 0")

    def get_acquire_state(self) -> int:
        """Get the current acquisition state (0 = stop, 1 = run)."""
        return int(self.query("ACQuire:STATE?"))

    def set_acquire_mode(self, mode: str) -> None:
        """Set the acquisition mode.

        Common modes: SAMPLE, PEAK, HIRES
        """
        self.write(f"ACQuire:MODe {mode}")

    def get_acquire_mode(self) -> str:
        """Get the current acquisition mode."""
        return self.query("ACQuire:MODe?")

    def set_stop_after(self, stop_after: str) -> None:
        """Set what to do after a run stops.

        Typical values:
            RUNSTOP (stop after a trigger)
            SEQUENCE (collect a fixed number of acquisitions)
        """
        self.write(f"ACQuire:STOPAfter {stop_after}")

    def get_num_acquisitions(self) -> int:
        """Read how many acquisitions have occurred since the last reset."""
        return int(self.query("ACQuire:NUMACq?"))

    # Trigger control helpers
    # -----------------------

    def set_trigger_type(self, trigger_type: str) -> None:
        """Set the trigger type.

        Example trigger types: EDGE, PULSE, RUNT
        """
        self.write(f"TRIGger:A:TYPe {trigger_type}")

    def set_trigger_edge(
        self,
        source: str = "CH1",
        level: float = 0.0,
        slope: str = "POS",
        coupling: str = "DC",
    ) -> None:
        """Configure an edge trigger.

        Args:
            source: Trigger source (e.g. CH1, CH2, MATH, REF1, REF2)
            level: Trigger level in volts
            slope: POS or NEG
            coupling: DC, AC, or GND
        """
        self.write(f"TRIGger:A:EDGE:SOUrce {source}")
        self.write(f"TRIGger:A:LEVel {level}")
        self.write(f"TRIGger:A:EDGE:SLOpe {slope}")
        self.write(f"TRIGger:A:EDGE:COUPling {coupling}")

    def get_trigger_state(self) -> str:
        """Query the current trigger state."""
        return self.query("TRIGger:STATE?")

    # Channel configuration
    # ---------------------

    def set_channel_scale(self, channel: int, volts_per_div: str) -> None:
        """Set the vertical scale of a channel (volts/div)."""
        self.write(f"CH{channel}:SCAle {volts_per_div}")

    def get_channel_scale(self, channel: int) -> float:
        """Get the vertical scale (volts/div) for a channel."""
        return float(self.query(f"CH{channel}:SCAle?"))

    def set_channel_position(self, channel: int, position: float) -> None:
        """Set the vertical position of a channel."""
        self.write(f"CH{channel}:POSition {position}")

    def get_channel_position(self, channel: int) -> float:
        """Get the vertical position of a channel."""
        return float(self.query(f"CH{channel}:POSition?"))

    def set_channel_coupling(self, channel: int, coupling: str) -> None:
        """Set the input coupling for a channel (e.g. DC, AC, GND)."""
        self.write(f"CH{channel}:COUPling {coupling}")

    def get_channel_coupling(self, channel: int) -> str:
        """Get the input coupling for a channel."""
        return self.query(f"CH{channel}:COUPling?")
    
    # Measurement configuration and retrieval
    # ---------------------

    def get_immediate_measurement(self) -> str:
        """Get configured measurement settings query ONLY"""
        return self.query(f"MEASU:IMM:VAL?")
    
    def set_immediate_type(self, meas_name):
        cmd = meas_name
        self.write(f"MEASU:IMM:TYP {cmd}")

    # Horizontal Configuration
    # ---------------------

    def set_horzontal_scale(self, sec_per_div: str) -> None:
        "Set Seconds per Division"
        self.write(f"HORizontal:SCAle {sec_per_div}")
    
    def get_horizontal_scale(self) -> str:
        "Get Seconds per division"
        return self.query(f"c")
    
    def set_record_length(self, num_of_samples: str) -> None:
        "Set record length"
        self.write(f"HORizontal:RECOrdlength {num_of_samples}")

    def get_record_lenth(self) -> str:
        "Get set record length"
        return self.query(f"HORizontal:RECOrdlength?")
    


    # Waveform data retrieval
    # -----------------------

    def set_waveform_data_source(self, source: str) -> None:
        """Set the waveform data source for CURVe? (e.g. CH1, CH2, MATH)."""
        self.write(f"DATa:SOUrce {source}")

    def set_waveform_data_width(self, width_bytes: int) -> None:
        """Set the number of bytes per waveform point (1 or 2)."""
        if width_bytes not in (1, 2):
            raise ValueError("width_bytes must be 1 or 2")
        self.write(f"DATa:WIDth {width_bytes}")

    def set_waveform_encoding(self, encoding: str) -> None:
        """Set the waveform output encoding (ASCII or BINARY)."""
        encoding = encoding.upper()
        if encoding not in ("ASCII", "SRI"):
            raise ValueError("encoding must be 'ASCII' or 'SRI'")
        self.write(f"WFMOutpre:ENCdg {encoding}")

    def set_waveform_start_stop(self, start: int = 1, stop: Optional[int] = None) -> None:
        """Set the start/stop points for waveform transfers."""
        self.write(f"DATa:STARt {start}")
        if stop is not None:
            self.write(f"DATa:STOP {stop}")

    def get_waveform_details(self):
        self.xZE = float(self.query(":WFMPRE:XZE?"))
        self.xIN = float(self.query(":WFMPRE:XIN?"))
        self.yZE = float(self.query(":WFMPRE:YZE?"))
        self.yMU = float(self.query(":WFMPRE:YMU?"))
        self.yOFF = float(self.query(":WFMPRE:YOFF?"))

        return self.xZE, self.xIN, self.yZE, self.yMU, self.yOFF


    def get_waveform(self, source: str = "CH1", max_points: Optional[int] = None) -> List[float]:
        """Retrieve waveform points from the specified source.

        This method uses ASCII mode to make parsing easier. If you need higher
        performance, set WFMOutpre:ENCdg to BINARY and parse the raw reply.
        """
        self.set_waveform_data_source(source)
        self.set_waveform_encoding("ASCII")
        self.set_waveform_data_width(1)
        if max_points is not None:
            self.set_waveform_start_stop(1, max_points)

        raw = self.query("CURVe?")
        return self._parse_curve_response(raw)

    def _parse_curve_response(self, raw: str) -> List[float]:
        """Parse a CURVe? response into a list of floats."""
        # Strip optional headers (e.g. ":CURVe " or ":CURVe: " )
        # and any leading non-numeric characters.
        self.get_waveform_details()
        raw = raw.strip()
        m = re.search(r"[+-]?[0-9]", raw)
        if m:
            raw = raw[m.start() :]

        # Split on commas and whitespace.
        values: List[float] = []
        for tok in re.split(r"[\s,]+", raw.strip()):
            if not tok:
                continue
            try:
                values.append(float(tok))
            except ValueError:
                # Ignore tokens that cannot be parsed
                continue
        scaled = []
        for value in values:
            result = ((value - self.yOFF) * self.yMU) + self.yZE
            scaled.append(result)
        return scaled


# Example usage
if __name__ == "__main__":
    # Replace with your actual VISA resource string.
    instr = TektronixTBS2000("USB0::0x0699::0x0363::C010101::INSTR")
    print(instr.idn_query())
    instr.run()
    # Grab a quick waveform from channel 1 (ASCII format)
    waveform = instr.get_waveform("CH1", max_points=1000)
    print(f"Read {len(waveform)} points")
    instr.stop()
    instr.close()
