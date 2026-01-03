import fitz  # PyMuPDF

def extract_text_from_pdf(pdf_path):
    text = ""
    with fitz.open(pdf_path) as doc:
        for page in doc:
            text += page.get_text()
    return text
def detect_cv_gaps(text):
    suggestions = []

    if "JavaScript" not in text and "React" not in text:
        suggestions.append("JavaScript veya React bilginiz eksik görünüyor, bir kurs önerisi düşünebilirsiniz.")

    if "internship" not in text.lower() and "staj" not in text.lower():
        suggestions.append("CV'nizde staj deneyimi yer almıyor olabilir.")

    if "LinkedIn" not in text and "linkedin.com" not in text:
        suggestions.append("LinkedIn profil bağlantınızı eklemeniz faydalı olabilir.")

    if "GitHub" not in text and "github.com" not in text:
        suggestions.append("GitHub profilinizi ekleyerek projelerinizi gösterebilirsiniz.")

    if not suggestions:
        suggestions.append("CV’niz oldukça güçlü görünüyor, belirgin bir eksiklik tespit edilmedi.")

    return suggestions
