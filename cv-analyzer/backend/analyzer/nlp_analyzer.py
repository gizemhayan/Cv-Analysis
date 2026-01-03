import re
import unicodedata
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional

# ============ Transformers (Türkçe NER) ============
# "savasy/bert-base-turkish-ner-cased" yaygın bir TR NER modelidir.
# Bulunamazsa pipeline=None olur ve regex fallback çalışır.
NER_MODEL_ID = "savasy/bert-base-turkish-ner-cased"
ner = None
try:
    from transformers import pipeline
    ner = pipeline(
        "token-classification",
        model=NER_MODEL_ID,
        aggregation_strategy="simple"
    )
except Exception:
    ner = None  # offline ya da paket yoksa regex ile devam

# =========================
# ===== Regex kalıpları ve Sabitler =======
# =========================
EMAIL_PAT = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_PAT = re.compile(r"(\+?\d{1,3}[\s\-.]?)?(\(?\d{3,4}\)?[\s\-.]?)?\d{3}[\s\-.]?\d{2}[\s\-.]?\d{2}")
URL_PAT   = re.compile(r"(https?://\S+|github\.com/\S+|gitlab\.com/\S+)", re.I)

DEGREE_PAT  = re.compile(r"\b(bsc|b\.?sc|bachelor|lisans|onlisans|msc|m\.?sc|master|yuksek\s*lisan(s|z)|phd|doktora|universite|university|fakulte|faculty)\b", re.I)
ROLE_PAT    = re.compile(r"\b(intern(ship)?|staj(yer)?|engineer|developer|manager|lead|specialist|designer|analyst|architect)\b", re.I)
COMPANY_PAT = re.compile(r"\b(company|firma|corp|inc|ltd|a\.s\.|a\.ş\.|sirket|startup)\b", re.I)

MONTH_PAT = r"[A-Za-zÇĞİÖŞÜçğıöşü\.]{3,9}|\d{1,2}"
YEAR_PAT  = r"(?:19|20)\d{2}"
DATE_RANGE_PAT = re.compile(
    rf"(?P<m1>{MONTH_PAT})\s*[/\.\s-]*\s*(?P<y1>{YEAR_PAT})\s*[-–—]\s*(?:(?P<m2>{MONTH_PAT})\s*[/\.\s-]*\s*(?P<y2>{YEAR_PAT})|(present|currently|halen|g[uü]ncel|mevcut|devam))",
    re.I
)
YEAR_RANGE_PAT = re.compile(rf"(?P<y1>{YEAR_PAT})\s*[-–—]\s*(?P<y2>{YEAR_PAT}|present|currently|halen|g[uü]ncel|mevcut|devam)", re.I)

def _heading_rx(words: List[str]) -> re.Pattern:
    joined = "|".join(words)
    return re.compile(rf"^\s*(\d+[\).\-\:]\s*)?({joined})\s*[:\-–—]?\s*$", re.I | re.UNICODE)

HEADINGS: Dict[str, List[re.Pattern]] = {
    "summary":        [_heading_rx(["summary","profile","about me","objective","ozet","özet","hakkimda","profil"])],
    "skills":         [_heading_rx(["skills","technical skills","tech stack","yetenekler","beceriler","teknik beceriler","teknik"])],
    "education":      [_heading_rx(["education","egitim","eğitim","akademik geçmiş","akademik gecmis","mezuniyet","okul"])],
    "experience":     [_heading_rx(["experience","work experience","employment","deneyim","is deneyimi","iş deneyimi","calisma gecmisi","çalışma geçmişi"])],
    "projects":       [_heading_rx(["project","projects","proje","projeler"])],
    "certifications": [_heading_rx(["certifications","certificates","certificate","sertifikalar","sertifika"])],
    "contact":        [_heading_rx(["contact","iletisim","iletişim"])],
}

HINTS: Dict[str, List[re.Pattern]] = {
    "summary":        [re.compile(r"\b(summary|profile|about me|objective|ozet|özet|hakkimda|profil)\b", re.I)],
    "skills":         [re.compile(r"\b(skills?|technical skills?|tech stack|yetenek(ler)?|beceri(ler)?|teknik)\b", re.I)],
    "education":      [DEGREE_PAT, re.compile(r"\b(education|egitim|eğitim|universite|university|fakulte|faculty|mezuniyet)\b", re.I)],
    "experience":     [re.compile(r"\b(experience|employment|deneyim|is deneyimi|iş deneyimi|calis(m|t)a|çalış(m|t)a)\b", re.I), ROLE_PAT, COMPANY_PAT, DATE_RANGE_PAT, YEAR_RANGE_PAT],
    "projects":       [re.compile(r"\b(projects?|proj(e|eler))\b", re.I), URL_PAT],
    "certifications": [re.compile(r"\b(certificates?|certifications?|certificate|sertifika(lar)?)\b", re.I)],
    "contact":        [EMAIL_PAT, PHONE_PAT, URL_PAT],
}

_EDU_ALIASES     = r"(education|egitim|eğitim|akademik|mezuniyet|university|universite|fakulte|faculty)"
_EXP_ALIASES     = r"(experience|work experience|employment|deneyim|is deneyimi|iş deneyimi|calisma|çalışma)"
_PROJ_ALIASES    = r"(projects?|proj(e|eler))"
_SKILLS_ALIASES  = r"(skills|technical skills|tech stack|yetenekler|beceriler|teknik beceriler|teknik)"
_CONTACT_ALIASES = r"(contact|iletisim|iletişim)"
_CERTS_ALIASES   = r"(certifications?|certificates?|sertifikalar?)"

_ANY_HEADING = re.compile(
    rf"^\s*(summary|profile|about me|objective|ozet|özet|hakkimda|profil|{_SKILLS_ALIASES}|{_EDU_ALIASES}|{_EXP_ALIASES}|{_PROJ_ALIASES}|{_CERTS_ALIASES}|{_CONTACT_ALIASES})\s*:?\s*$",
    flags=re.I | re.M | re.UNICODE
)

EDU_ORG_RX  = re.compile(r"\b(universite|university|fak(ülte|ulte)|department|bölüm)\b", re.I)
LOCATION_RX = re.compile(r"\b(izmir|ankara|istanbul|turkey|türkiye|serbia|belgrade|manisa|celal\s*bayar)\b", re.I)

TECH_WORDS = re.compile(
    r"\b(python|java(script)?|typescript|react|node(\.js)?|express|spring|html|css|sass|tailwind|sql|mysql|postgres|mongodb|firebase|docker|kubernetes|linux|git(hub)?|flask|django|fastapi|rest|api|oop|aws|gcp|azure|redux|vite|webpack|nlp)\b",
    re.I
)

# =========================
# ===== Yardımcılar =======
# =========================
def _norm(s: str) -> str:
    if not s: return ""
    s = s.lower()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s

def _lines(text: str) -> List[str]:
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]

def _clip(s: str, n: int = 280) -> str:
    s = (s or "").replace("\u00A0", " ").strip()
    return (s[:n] + "…") if len(s) > n else s

def _clean_noise(s: str) -> str:
    s = re.sub(r"\s{2,}", " ", s).strip(" ,;|-—").strip()
    return s

def _extract_section_text(raw_text: str, alias_pattern: str) -> str:
    head = re.compile(rf"^\s*{alias_pattern}\s*:?\s*$", flags=re.I | re.M | re.UNICODE)
    m = head.search(raw_text or "")
    if not m:
        return ""
    start = m.end()
    n = _ANY_HEADING.search(raw_text, pos=start)
    end = n.start() if n else len(raw_text)
    return raw_text[start:end].strip()

# =========================
#   Bölüm-özel çıkarıcılar
# =========================
def _extract_summary(lines: List[str]) -> str:
    text = "\n".join(lines)
    for key in ["profile","about me","summary","ozet","özet","hakkimda","profil"]:
        blk = _extract_section_text(text, key)
        if blk and len(blk.split()) > 10:
            return _clip(_clean_noise(blk), 300)
    first_block = " ".join(lines[:6])
    if len(first_block.split()) > 10:
        cleaned = re.sub(r"^\s*(linkedin|github|experience|profile|about me|summary|objective|hakkimda)\s*[:\-–—]?\s*", "", first_block, flags=re.I)
        return _clip(_clean_noise(cleaned), 300)
    return ""

def _extract_skills(lines: List[str]) -> str:
    """
    Skills bloğunu bul; varsa önce teknik terimleri (TECH_WORDS) al.
    Hiç teknik yoksa 'Digital Marketing', 'Communication' gibi kısa genel becerileri listele.
    """
    text = "\n".join(lines)
    blk = _extract_section_text(text, _SKILLS_ALIASES)
    if not blk:
        return ""

    raw_tokens: List[str] = []
    for ln in _lines(blk):
        parts = re.split(r"[•·\-–—/|,;]\s*|\s{2,}", ln)
        for p in parts:
            t = p.strip()
            if not t:
                continue
            if EDU_ORG_RX.search(t) or LOCATION_RX.search(t):
                continue
            if len(t) > 40:
                continue
            raw_tokens.append(t)

    picked: List[str] = [t for t in raw_tokens if TECH_WORDS.search(t)]

    # teknik yoksa; genel becerilerden makul kısa olanları al
    if not picked:
        for t in raw_tokens:
            wc = len(t.split())
            if 1 <= wc <= 5 and not re.search(r"\b(year|univ|univer|degree|bölüm|fak|department)\b", t, re.I):
                picked.append(t)

    seen, uniq = set(), []
    for t in picked:
        k = _norm(t)
        if len(k) > 2 and k not in seen:
            seen.add(k); uniq.append(t)

    return _clip(" · ".join(uniq[:24]))


    # 1) TEKNİK BECERİLERİ ÖNCELE
    picked: List[str] = []
    for t in raw_tokens:
        if TECH_WORDS.search(t):
            picked.append(t)

    # 2) HİÇ teknik çıkmadıysa, genel becerilerden makul kısa ifadeleri al
    if not picked:
        generic = []
        for t in raw_tokens:
            # 1–5 kelime aralığı, sayısal/derece/kurum gibi görünmesin
            wc = len(t.split())
            if 1 <= wc <= 5 and not re.search(r"\b(year|univ|univer|degree|bölüm|fak|department)\b", t, re.I):
                generic.append(t)
        picked = generic

    # benzersizleştir + kısalt
    seen, uniq = set(), []
    for t in picked:
        k = _norm(t)
        if len(k) > 2 and k not in seen:
            seen.add(k); uniq.append(t)

    return _clip(" · ".join(uniq[:24]))


def _extract_education(lines: List[str]) -> str:
    text = "\n".join(lines)
    blk = _extract_section_text(text, _EDU_ALIASES)
    cand = _lines(blk) if blk else lines
    rows = []
    for ln in cand:
        if re.search(r"\b(universite|university|fak(ülte|ulte))\b", ln, re.I):
            row = re.sub(r"\b(fak(ülte|ulte)|department|bölüm)\b.*", "", ln, flags=re.I).strip()
            if row:
                rows.append(_clean_noise(row))
    final_rows = []
    for r in rows:
        m = re.search(r".*\b(lisans|onlisans|master|doktora)\b.*", r, re.I)
        final_rows.append(m.group(0) if m else r)
    return _clip(" | ".join(final_rows[:3]))

def _extract_experience(lines: List[str]) -> str:
    text = "\n".join(lines)
    blk = _extract_section_text(text, _EXP_ALIASES)
    cand = _lines(blk) if blk else lines
    items, buf = [], []
    for ln in cand:
        s = ln.strip()
        if not s: 
            continue
        if EMAIL_PAT.search(s) or URL_PAT.search(s): 
            continue
        if any(re.search(pat, s, re.I) for pat in [_EDU_ALIASES, _PROJ_ALIASES]): 
            continue
        buf.append(s)
        buf = buf[-3:]
        joined = " ".join(buf)
        if ROLE_PAT.search(joined) or COMPANY_PAT.search(joined) or DATE_RANGE_PAT.search(joined):
            item = joined
            item = DATE_RANGE_PAT.sub("", item)
            item = YEAR_RANGE_PAT.sub("", item)
            item = PHONE_PAT.sub("", item)
            item = re.sub(r"\b(project(s)?|proje(ler)?)\b", "", item, flags=re.I)
            item = re.sub(r"\b(izmir|ankara|istanbul|turkey|türkiye|serbia|belgrade|manisa|celal\s*bayar|university|universite|faculty|fak(ülte|ulte))\b", "", item, flags=re.I)
            item = re.sub(r"\s{2,}", " ", item).strip(" -—,")
            if item and item not in items:
                items.append(item)
        if len(items) >= 4: 
            break
    return _clip(" | ".join(items), 300)

def _extract_projects(lines: List[str]) -> str:
    """
    Projects bloğu varsa ilk 3 satırı al.
    Yoksa tüm metinde 'project' geçen satırları veya repo linklerini ara.
    """
    text = "\n".join(lines)
    blk = _extract_section_text(text, _PROJ_ALIASES)

    rows = []
    source = blk if blk else text

    for ln in _lines(source):
        s = ln.strip()
        if not s:
            continue
        # proje ipucu: 'project' kelimesi veya URL
        if re.search(r"\bproject(s)?\b", s, re.I) or URL_PAT.search(s):
            s = DATE_RANGE_PAT.sub("", s)
            s = YEAR_RANGE_PAT.sub("", s)
            s = PHONE_PAT.sub("", s)
            s = re.sub(r"\s{2,}", " ", s).strip(" -—,")
            rows.append(s)
        if len(rows) >= 3:
            break

    if rows:
        return _clip(" | ".join(rows))

    # Hiç çıkmadı → fallback: GitHub/GitLab linkleri
    urls = [m.group(0) for m in URL_PAT.finditer(text)
            if ("github.com" in m.group(0).lower() or "gitlab.com" in m.group(0).lower())]
    return " | ".join(urls[:3]) if urls else ""




def _extract_certs(lines: List[str]) -> str:
    text = "\n".join(lines)
    blk = _extract_section_text(text, _CERTS_ALIASES)
    cand = _lines(blk) if blk else lines
    rows = []
    for ln in cand:
        if re.search(r"\b(certificates?|certifications?|certificate|sertifika(lar)?)\b", ln, re.I):
            rows.append(_clean_noise(ln))
    return _clip(" | ".join(rows[:3]))

def _extract_contact(raw_text: str) -> str:
    text = "\n".join(_lines(raw_text))
    blk = _extract_section_text(text, _CONTACT_ALIASES)
    if blk:
        text = blk
    parts = []
    m = EMAIL_PAT.search(text or "")
    if m: parts.append(m.group(0))
    m = PHONE_PAT.search(text or "")
    if m: parts.append(m.group(0))
    m = URL_PAT.search(text or "")
    if m: parts.append(m.group(0))
    return " | ".join(parts)

# ====== Transformers destekleyici: ORG/LOC/PER yakala ======
def _ner_entities(text: str) -> Dict[str, List[str]]:
    out = {"PER": [], "ORG": [], "LOC": [], "MISC": []}
    if not ner or not text:
        return out
    try:
        preds = ner(text[:10000])  # güvenli kısım
        for p in preds:
            label = (p.get("entity_group") or p.get("entity") or "").upper()
            word  = p.get("word", "").strip()
            if not word:
                continue
            if label in out:
                out[label].append(word)
    except Exception:
        pass
    # uniq
    for k,v in out.items():
        seen, uniq = set(), []
        for t in v:
            if t not in seen:
                seen.add(t); uniq.append(t)
        out[k] = uniq[:20]
    return out

# =========================
# ====== Ana analiz =======
# =========================
def analyze_sections(raw_text: str, strict: bool = False) -> Dict[str, dict]:
    lines = _lines(raw_text or "")
    text_norm = _norm(raw_text or "")
    report: Dict[str, dict] = {}

    # SUMMARY
    summary = _extract_summary(lines)
    report["summary"] = {
        "present": bool(summary),
        "confidence": 0.95 if summary else 0.0,
        "detail": {"snippet": summary}
    }

    # SKILLS
    skills = _extract_skills(lines)
    hit_sk = any(p.search(text_norm) for p in HINTS["skills"])
    report["skills"] = {
        "present": bool(skills),                # <-- sadece içerik varsa Var
        "confidence": 0.85 if skills else (0.35 if hit_sk else 0.0),
        "detail": {"snippet": skills}
    }

    # EDUCATION
    edu = _extract_education(lines)
    hit_ed = any(p.search(text_norm) for p in HINTS["education"])
    report["education"] = {
        "present": bool(edu),
        "confidence": 0.85 if edu else (0.4 if hit_ed else 0.0),
        "detail": {"snippet": edu}
    }

    # EXPERIENCE
    exp = _extract_experience(lines)
    hit_ex = any(p.search(text_norm) for p in HINTS["experience"])
    conf_ex = 0.8 if exp and (ROLE_PAT.search(exp) or COMPANY_PAT.search(exp)) else (0.65 if exp else (0.4 if hit_ex else 0.0))
    report["experience"] = {
        "present": bool(exp),
        "confidence": conf_ex,
        "detail": {"snippet": exp}
    }

    # PROJECTS
    prj = _extract_projects(lines)
    hit_pr = any(p.search(text_norm) for p in HINTS["projects"])
    report["projects"] = {
        "present": bool(prj),
        "confidence": 0.8 if prj else (0.4 if hit_pr else 0.0),
        "detail": {"snippet": prj}
    }

    # CERTIFICATIONS
    certs = _extract_certs(lines)
    hit_ce = any(p.search(text_norm) for p in HINTS["certifications"])
    report["certifications"] = {
        "present": bool(certs),
        "confidence": 0.8 if certs else (0.45 if hit_ce else 0.0),
        "detail": {"snippet": certs}
    }

    # CONTACT
    contact = _extract_contact(raw_text)
    report["contact"] = {
        "present": bool(contact),
        "confidence": 0.95 if contact else 0.0,
        "detail": {"snippet": contact}
    }

    ents = _ner_entities(raw_text)
    if any(ents.values()):
        report["ner_entities"] = ents

    return report

# =========================
# ====== Öneriler =========
# =========================
def build_suggestions(sections: Dict[str, dict]) -> Dict[str, List[str]]:
    tips: Dict[str, List[str]] = {}
    if not sections.get("projects", {}).get("present"):
        tips["projects"] = [
            "Başlık ekle: Projects / Projeler.",
            "Her proje: Amaç → Rol → Tech Stack → Sonuç (ölçülebilir).",
            "Link ekle (GitHub/Canlı URL)."
        ]
    if not sections.get("certifications", {}).get("present"):
        tips["certifications"] = [
            "Varsa resmi sertifikaları başlık altında listele (yyyy).",
            "Sadece 'Certificate' geçenleri ekle (kurs isimlerinden ayrı)."
        ]
    if not sections.get("contact", {}).get("present"):
        tips["contact"] = [
            "E-posta ve telefon tek satır: email@domain.com | +90 xxx xxx xx xx",
            "LinkedIn tam URL'yi ekle."
        ]
    return tips

# =========================
# ===== GAP Analizi =======
# =========================
def _months_between(d1: datetime, d2: datetime) -> int:
    return abs((d2.year - d1.year)*12 + (d2.month - d1.month))

def detect_gaps(raw_text: str, min_months: int = 3) -> List[Dict[str, Any]]:
    exp_text = _extract_section_text(raw_text or "", _EXP_ALIASES)
    edu_text = _extract_section_text(raw_text or "", _EDU_ALIASES)
    intervals: List[Tuple[datetime, datetime]] = []
    for part in (exp_text, edu_text):
        if not part: continue
        for m in YEAR_RANGE_PAT.finditer(part):
            y1 = m.group("y1"); y2 = m.group("y2")
            try:
                s = datetime(int(y1), 1, 1)
                e = datetime(datetime.now().year if not y2.isdigit() else int(y2), 12, 1)
                if e >= s:
                    intervals.append((s, e))
            except: 
                pass
    if not intervals: 
        return []
    intervals.sort(key=lambda x: x[0])
    gaps: List[Dict[str, Any]] = []
    for (s1, e1), (s2, e2) in zip(intervals[:-1], intervals[1:]):
        if s2 > e1:
            months = _months_between(e1, s2)
            if months >= min_months:
                gaps.append({"from": e1.strftime("%b %Y"), "to": s2.strftime("%b %Y"), "months": months})
    return gaps

# =========================
# ===== Public wrapper =====
# =========================
def analyze_cv(raw_text: str, strict: bool = False) -> Dict[str, Any]:
    sections = analyze_sections(raw_text, strict=strict)
    suggestions = build_suggestions(sections)
    gaps = detect_gaps(raw_text)
    profile_preview = sections.get("summary", {}).get("detail", {}).get("snippet", "")
    return {
        "text_full": raw_text or "",
        "profile_preview": profile_preview,
        "sections": sections,
        "suggestions": suggestions,
        "gaps": gaps,
        "nlp_backend": "transformers" if ner else "regex-fallback"
    }
