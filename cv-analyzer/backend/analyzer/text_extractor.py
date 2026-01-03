import fitz  # PyMuPDF

def extract_text_from_pdf(file_path: str) -> str:
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            page_text = page.get_text("text") or ""
            page_text = page_text.replace("\u00A0", " ")
            text += page_text + "\n"
    return text.strip()
