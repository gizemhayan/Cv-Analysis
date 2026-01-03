from flask import Flask, request, jsonify
from flask_cors import CORS
import fitz  # PyMuPDF
from docx import Document
import spacy

app = Flask(__name__)
CORS(app)  # Frontend'den gelen istekleri kabul etmek için
# spaCy modelini yükleyin (Türkçe için 'tr_core_news_sm' kullanabilirsiniz)
# python -m spacy download tr_core_news_sm
nlp = spacy.load("tr_core_news_sm")

def extract_text_from_pdf(file_path):
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            text += page.get_text()
    return text

def extract_text_from_docx(file_path):
    doc = Document(file_path)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

def analyze_cv(text):
    # Bu kısım, NLP analizinin yapılacağı yerdir.
    # Şimdilik basit bir anahtar kelime tespiti yapalım.
    # İlerleyen aşamalarda daha karmaşık analizler ekleyeceğiz.

    doc = nlp(text.lower())
    
    # Beceri anahtar kelimeleri
    keywords_skills = ["python", "javascript", "sql", "java", "html", "css", "flask", "api", "nlp", "veri bilimi"]
    
    found_skills = []
    for token in doc:
        if token.text in keywords_skills and token.text not in found_skills:
            found_skills.append(token.text)
            
    return {
        "text_content": text,
        "extracted_skills": found_skills,
        "missing_skills": [skill for skill in keywords_skills if skill not in found_skills]
    }

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'cv_file' not in request.files:
        return jsonify({"error": "Dosya bulunamadı"}), 400

    file = request.files['cv_file']

    if file.filename == '':
        return jsonify({"error": "Dosya seçilmedi"}), 400

    if file:
        file_path = f"uploads/{file.filename}"
        # Yüklenen dosyaları saklamak için bir "uploads" klasörü oluşturmalısınız.
        # Bu basit bir örnek olduğu için doğrudan işleyebiliriz.
        file.save(file_path)

        text = ""
        if file_path.endswith('.pdf'):
            text = extract_text_from_pdf(file_path)
        elif file_path.endswith('.docx'):
            text = extract_text_from_docx(file_path)
        
        analysis_result = analyze_cv(text)

        return jsonify(analysis_result)

if __name__ == '__main__':
    # Yüklenen dosyalar için bir "uploads" klasörü oluşturun
    import os
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    app.run(debug=True)