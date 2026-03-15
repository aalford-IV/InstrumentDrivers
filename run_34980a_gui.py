#!/usr/bin/env python3
"""
Launcher script for Keysight 34980A GUI application.

This script provides a convenient way to run the Keysight 34980A control GUI.
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from keysight_34980a_gui import main

if __name__ == "__main__":
    main()
