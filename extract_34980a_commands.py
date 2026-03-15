#!/usr/bin/env python3
"""
Extract detailed command information from 34980A PDF manual.
"""

import pdfplumber
import re


def extract_pdf_text(pdf_path, start_page=0, end_page=None):
    """Extract text from specific PDF pages."""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            end_page = min(end_page or len(pdf.pages), len(pdf.pages))

            for i in range(start_page, end_page):
                page = pdf.pages[i]
                page_text = page.extract_text()
                if page_text:
                    text += f"\n=== PAGE {i + 1} ===\n{page_text}\n"

            return text
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return None


def search_for_commands(text):
    """Search for SCPI commands in the text."""
    commands = []

    # Common SCPI command patterns
    patterns = [
        r"\*IDN\?",  # Identification
        r"MEASure:.*?\?",  # Measurement commands
        r"CONFigure:.*?\?",  # Configuration commands
        r"SENSe:.*?\?",  # Sense commands
        r"SOURce:.*?\?",  # Source commands
        r"ROUTe:.*?\?",  # Routing commands
        r"SYSTem:.*?\?",  # System commands
        r"STATus:.*?\?",  # Status commands
        r"[A-Z]+:[A-Z]+.*?\?",  # General command pattern
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        commands.extend(matches)

    return list(set(commands))  # Remove duplicates


def main():
    pdf_path = "9018-61230.pdf"

    print("Extracting detailed command information from 34980A PDF...")
    print("=" * 60)

    # Extract from different sections
    sections = [
        ("Introduction and Setup", 0, 50),
        ("Measurement Commands", 100, 200),
        ("Configuration Commands", 200, 300),
        ("Routing Commands", 300, 400),
        ("System Commands", 400, 500),
        ("Status Commands", 500, 600),
    ]

    all_commands = set()

    for section_name, start, end in sections:
        print(f"\n{section_name} (Pages {start + 1}-{end + 1}):")
        print("-" * 40)

        text = extract_pdf_text(pdf_path, start, end)
        if text:
            # Look for key information
            if "MEASURE" in text.upper():
                print("✓ Measurement commands found")
            if "CONFIGURE" in text.upper():
                print("✓ Configuration commands found")
            if "ROUTE" in text.upper():
                print("✓ Routing commands found")
            if "SYSTEM" in text.upper():
                print("✓ System commands found")

            # Extract commands
            commands = search_for_commands(text)
            if commands:
                print(f"Found {len(commands)} command patterns")
                all_commands.update(commands)

                # Show first few examples
                for cmd in sorted(list(commands))[:10]:
                    print(f"  - {cmd}")

    print(f"\n{'=' * 60}")
    print(f"TOTAL UNIQUE COMMANDS FOUND: {len(all_commands)}")
    print(f"{'=' * 60}")

    # Look for specific important commands
    print("\nKEY COMMANDS TO IMPLEMENT:")
    key_commands = [
        "*IDN?",
        "*RST",
        "*CLS",
        "*OPC?",
        "MEASure:VOLTage:DC?",
        "MEASure:CURRent:DC?",
        "MEASure:RESistance?",
        "MEASure:TEMPerature?",
        "CONFigure:VOLTage:DC",
        "CONFigure:CURRent:DC",
        "ROUTe:SCAN",
        "ROUTe:OPEN",
        "ROUTe:CLOSE",
        "SYSTem:ERRor?",
        "STATus:OPERation?",
    ]

    for cmd in key_commands:
        if any(cmd.upper() in c.upper() for c in all_commands):
            print(f"✓ {cmd}")
        else:
            print(f"✗ {cmd}")


if __name__ == "__main__":
    main()
