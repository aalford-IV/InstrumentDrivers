#!/usr/bin/env python3
"""
Quick analysis of 34980A capabilities from PDF.
"""

import pdfplumber
import re


def main():
    pdf_path = "9018-61230.pdf"

    print("34980A Quick Analysis")
    print("=" * 30)

    try:
        with pdfplumber.open(pdf_path) as pdf:
            # Check table of contents (usually first few pages)
            toc_text = ""
            for i in range(min(10, len(pdf.pages))):
                page = pdf.pages[i]
                text = page.extract_text()
                if text:
                    toc_text += text + "\n"

            print("TABLE OF CONTENTS ANALYSIS:")
            print("-" * 30)

            # Look for key sections
            sections = [
                "MEASURE",
                "CONFIGURE",
                "ROUTE",
                "SYSTEM",
                "STATUS",
                "CALIBRATION",
                "TRIGGER",
                "MEMORY",
            ]

            for section in sections:
                if section in toc_text.upper():
                    print(f"✓ {section} commands available")

            # Look for interface information
            if "USB" in toc_text.upper():
                print("✓ USB interface supported")
            if "GPIB" in toc_text.upper():
                print("✓ GPIB interface supported")
            if "LAN" in toc_text.upper():
                print("✓ LAN interface supported")

            # Look for module information
            if "MODULE" in toc_text.upper():
                print("✓ Plug-in modules supported")

            print("\nSAMPLE COMMANDS FROM MANUAL:")
            print("-" * 30)

            # Search for common SCPI commands in the text
            sample_commands = [
                "*IDN?",
                "*RST",
                "*CLS",
                "*OPC?",
                "MEAS:VOLT:DC?",
                "MEAS:CURR:DC?",
                "MEAS:RES?",
                "MEAS:TEMP?",
                "CONF:VOLT:DC",
                "CONF:CURR:DC",
                "ROUT:SCAN",
                "ROUT:OPEN",
                "ROUT:CLOSE",
                "SYST:ERR?",
                "STAT:OPER?",
            ]

            # Search through first 100 pages for these commands
            found_commands = set()
            for i in range(min(100, len(pdf.pages))):
                page = pdf.pages[i]
                text = page.extract_text()
                if text:
                    for cmd in sample_commands:
                        if cmd.upper() in text.upper():
                            found_commands.add(cmd)

            for cmd in sorted(found_commands):
                print(f"✓ {cmd}")

            print(
                f"\nFound {len(found_commands)} out of {len(sample_commands)} expected commands"
            )

            # Look for module types
            print("\nMODULE TYPES:")
            print("-" * 30)

            module_patterns = [
                r"34921A",
                r"34922A",
                r"34923A",
                r"34924A",
                r"34925A",
                r"34931A",
                r"34932A",
                r"34933A",
                r"34937A",
                r"34938A",
                r"34941A",
                r"34942A",
                r"34943A",
                r"34944A",
                r"34945A",
                r"34946A",
                r"34947A",
                r"34948A",
                r"34950A",
                r"34951A",
                r"34952A",
                r"34959A",
            ]

            modules_found = set()
            for i in range(min(50, len(pdf.pages))):
                page = pdf.pages[i]
                text = page.extract_text()
                if text:
                    for pattern in module_patterns:
                        if re.search(pattern, text):
                            modules_found.add(pattern)

            if modules_found:
                print("Supported modules:")
                for module in sorted(modules_found):
                    print(f"  - {module}")
            else:
                print("No specific modules identified in first 50 pages")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
