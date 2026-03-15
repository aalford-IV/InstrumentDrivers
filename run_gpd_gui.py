#!/usr/bin/env python3
"""
Launcher script for GPD-X303S GUI application.

This script provides a convenient way to run the GPD-X303S control GUI.
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gpd_x303s_gui import main

if __name__ == "__main__":
    main()
