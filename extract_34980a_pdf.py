#!/usr/bin/env python3
"""
Extract text from 34980A PDF manual for analysis.
"""

import pdfplumber
import sys


def extract_pdf_text(pdf_path, max_pages=None):
    """Extract text from PDF file."""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            pages_to_process = (
                min(max_pages, len(pdf.pages)) if max_pages else len(pdf.pages)
            )

            for i in range(pages_to_process):
                page = pdf.pages[i]
                page_text = page.extract_text()
                if page_text:
                    text += f"\n=== PAGE {i + 1} ===\n{page_text}\n"

            return text
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return None


def main():
    pdf_path = "9018-61230.pdf"

    print("Extracting text from 34980A PDF manual...")
    print("=" * 50)

    # First, get basic info
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"Total pages: {len(pdf.pages)}")
    except Exception as e:
        print(f"Error opening PDF: {e}")
        sys.exit(1)

    # Extract first few pages for overview
    text = extract_pdf_text(pdf_path, max_pages=20)
    if text:
        print("First 20 pages extracted:")
        print(text[:2000])  # First 2000 chars

        # Look for key sections
        print("\n" + "=" * 50)
        print("SEARCHING FOR KEY INFORMATION:")
        print("=" * 50)

        # Search for communication info
        if "USB" in text.upper():
            print("✓ USB communication mentioned")
        if "GPIB" in text.upper():
            print("✓ GPIB communication mentioned")
        if "LAN" in text.upper():
            print("✓ LAN communication mentioned")
        if "RS-232" in text.upper():
            print("✓ RS-232 communication mentioned")

        # Search for SCPI
        if "SCPI" in text.upper():
            print("✓ SCPI protocol mentioned")

        # Search for commands
        if "*IDN" in text.upper():
            print("✓ *IDN? command mentioned")

        # Search for modules
        if "MODULE" in text.upper():
            print("✓ Modules mentioned")

        # Search for channels
        if "CHANNEL" in text.upper():
            print("✓ Channels mentioned")

    else:
        print("Failed to extract text from PDF")


if __name__ == "__main__":
    main()
