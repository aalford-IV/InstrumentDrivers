# Instrument Drivers Collection

A collection of Python instrument drivers with GUI interfaces for various laboratory instruments.

## Available Drivers

### DAQ970A Data Acquisition System
- **Driver**: `daq970a_driver.py`
- **GUI**: `run_gui.py`
- **Protocol**: SCPI over VISA
- **Features**: Voltage, current, resistance, temperature measurements

### Korad KD3000/6000 Series Power Supply
- **Driver**: `korad_ps_driver.py`
- **GUI**: `run_korad_gui.py`
- **Protocol**: Serial ASCII commands
- **Features**: Voltage/current control, measurements, protection settings

### GW Instek GPD-X303S Series Power Supply
- **Driver**: `gpd_x303s_driver.py`
- **GUI**: `run_gpd_gui.py`
- **Protocol**: Serial SCPI commands
- **Features**: Multi-channel voltage/current control, measurements, tracking modes, memory functions

### Keysight 34980A Multifunction Switch/Measure Unit
- **Driver**: `keysight_34980a_driver.py`
- **GUI**: `run_34980a_gui.py`
- **Protocol**: SCPI over VISA
- **Features**: Multi-function measurements, switching/routing, plug-in modules, triggering, memory

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. For VISA communication (DAQ970A):
   - On Windows: Install NI-VISA or use pyvisa-py
   - On Linux/Mac: Install pyvisa-py or NI-VISA

3. For serial communication (Korad PS):
   - pyserial is included in requirements.txt

## Usage

### DAQ970A GUI Application

Run the DAQ970A GUI:
```bash
python run_gui.py
```

The GUI provides:
- **Connection Panel**: Enter VISA resource string and connect to instrument
- **Measurement Configuration**: Select measurement type, channels, and parameters
- **Results Display**: View measurement results in real-time

### Korad PS GUI Application

Run the Korad PS GUI:
```bash
python run_korad_gui.py
```

The GUI provides:
- **Connection Panel**: Select serial port and connect to power supply
- **Control Panel**: Set voltage, current, and protection values
- **Output Control**: Turn output on/off with visual feedback
- **Status Display**: Real-time voltage, current, and status information

### GPD-X303S GUI Application

Run the GPD-X303S GUI:
```bash
python run_gpd_gui.py
```

The GUI provides:
- **Connection Panel**: Select serial port and baud rate for power supply
- **Multi-Channel Control**: Tabbed interface for up to 4 channels (depending on model)
- **Settings Control**: Set voltage and current limits for each channel
- **Output Control**: Individual output control for each channel with visual feedback
- **Global Controls**: Beep control, panel lock, settings save/recall
- **Status Display**: Real-time measurements and status information for all channels

### 34980A GUI Application

Run the 34980A GUI:
```bash
python run_34980a_gui.py
```

The GUI provides:
- **Connection Panel**: Enter VISA resource string and connect to instrument
- **Measurements Tab**: Configure and perform various measurements (voltage, current, resistance, frequency, temperature)
- **Switching Tab**: Control channel routing and switching operations
- **System Tab**: View system information, run diagnostics, save/recall configurations
- **Results Display**: Real-time measurement results with tabular and text output

### Tektronix TBS2000 / TBS2000B GUI Application

Run the GUI:
```bash
python run_tbs2000_gui.py
```

The GUI provides:
- **Connection Panel**: Discover VISA resources and connect to the scope
- **Acquisition Controls**: Run/Stop, acquisition mode, stop behavior, and acquisition count
- **Trigger Setup**: Configure edge trigger source, level, slope, and coupling
- **Channel Settings**: Configure vertical scale, position, and coupling per channel
- **Waveform Retrieval**: Fetch waveform points from the scope and view a summary
- **Raw SCPI**: Send arbitrary SCPI commands and view the response

### Tektronix TBS2000 / TBS2000B Oscilloscope
- **Driver**: `tektronix_tbs2000_driver.py`
- **Protocol**: SCPI over VISA
- **Features**: Query identification, run/stop acquisition, basic trigger configuration, channel scaling, and waveform transfer support
### Programmatic Usage

#### DAQ970A
```python
from daq970a_driver import DAQ970A

# Connect to the instrument
daq = DAQ970A('USB0::0x2A8D::0x5001::MY12345678::INSTR')

# Measure DC voltage on channels 101 and 102
voltages = daq.measure_voltage_dc([101, 102])
print(f"DC Voltages: {voltages}")

daq.close()
```

#### Korad Power Supply
```python
from korad_ps_driver import KoradPS

# Connect to the power supply
ps = KoradPS('COM1')

if ps.connect():
    # Set voltage to 12V and current limit to 1A
    ps.set_voltage(12.0)
    ps.set_current(1.0)

    # Turn output on
    ps.output_on()

    # Read measurements
    voltage, current = ps.get_measurements()
    print(f"Output: {voltage:.3f}V, {current:.3f}A")

    ps.disconnect()
```

#### GPD-X303S Power Supply
```python
from gpd_x303s_driver import GPDX303S

# Connect to the power supply (adjust port and baud rate as needed)
ps = GPDX303S('COM1', baudrate=9600)

if ps.connect():
    # Set voltage to 12V and current limit to 1A on channel 1
    ps.set_voltage(12.0, channel=1)
    ps.set_current(1.0, channel=1)

    # Turn output on for channel 1
    ps.output_on(channel=1)

    # Read measurements for all channels
    measurements = ps.get_all_measurements()
    for i, (voltage, current) in enumerate(measurements, 1):
        print(f"CH{i}: {voltage:.3f}V, {current:.3f}A")

    ps.disconnect()
```

#### 34980A Multifunction Switch/Measure Unit
```python
from keysight_34980a_driver import Keysight34980A

# Connect to the instrument
instr = Keysight34980A('USB0::0x0957::0x1A07::MY12345678::INSTR')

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

instr.close()
```

## Finding Your Instruments

### DAQ970A (VISA)
```python
import pyvisa
rm = pyvisa.ResourceManager()
resources = rm.list_resources()
print("Available resources:", resources)
```
Look for a resource starting with `USB0::0x2A8D::0x5001` (Keysight vendor/product ID).

### Korad PS (Serial)
```python
import serial.tools.list_ports
ports = serial.tools.list_ports.comports()
for port in ports:
    print(f"{port.device}: {port.description}")
```

### GPD-X303S (Serial)
```python
import serial.tools.list_ports
ports = serial.tools.list_ports.comports()
for port in ports:
    print(f"{port.device}: {port.description}")
```
Look for USB-to-serial adapters or direct serial ports. The GPD-X303S typically uses 9600, 57600, or 115200 baud rates.

### 34980A (VISA)
```python
import pyvisa
rm = pyvisa.ResourceManager()
resources = rm.list_resources()
print("Available resources:", resources)
```
Look for a resource starting with `USB0::0x0957::0x1A07` (Keysight 34980A vendor/product ID).

## Notes

- The drivers use the respective instrument protocols as documented in their manuals
- All measurements return appropriate data types (floats, lists, etc.)
- GUIs provide real-time feedback and error handling
- Serial communication uses standard settings (9600 baud, 8N1) for Korad PS and GPD-X303S
- GPD-X303S supports multiple channels (2-4 depending on model) with independent control
- 34980A is a modular instrument supporting various plug-in modules for different measurement and switching functions