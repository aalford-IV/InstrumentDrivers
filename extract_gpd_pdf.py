import pdfplumber

with pdfplumber.open('UM_GPD-X303S_20220324_VC_E.pdf') as pdf:
    for i, page in enumerate(pdf.pages[:20]):  # First 20 pages
        text = page.extract_text()
        if text:
            print(f"=== Page {i+1} ===")
            print(text[:1000])  # First 1000 chars per page
            print("\n")