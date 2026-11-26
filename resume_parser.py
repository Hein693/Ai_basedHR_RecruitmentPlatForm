import os
import re
import json
from typing import Dict, Any, List, Optional, Tuple
from pypdf import PdfReader
import docx

def extract_text_from_file(file_path: str) -> str:
    """
    Extracts text from PDF, DOCX, or TXT file.
    """
    if not os.path.exists(file_path):
        return ""

    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    
    try:
        if ext == ".pdf":
            reader = PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        elif ext in (".docx", ".doc"):
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                text += para.text + "\n"
        elif ext == ".txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
    except Exception as e:
        print(f"[Parser Error] Failed to extract text from {file_path}: {e}")

    return text.strip()


def extract_email(text: str) -> Optional[str]:
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    matches = re.findall(email_pattern, text)
    return matches[0] if matches else None


def extract_phone(text: str) -> Optional[str]:
    # Matches international and standard phone formats
    phone_pattern = r'(?:(?:\+?(\d{1,3}))?[-. (]*)?(?:\(?\d{2,4}\)?[-. ]*)?\d{3,4}[-. ]*\d{3,4}'
    matches = re.finditer(phone_pattern, text)
    for m in matches:
        candidate = m.group(0).strip()
        # Ensure it has at least 7 digits to avoid false positives with dates/numbers
        digits = re.sub(r'\D', '', candidate)
        if 7 <= len(digits) <= 15:
            return candidate
    return None


def extract_years_experience(text: str) -> float:
    patterns = [
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:relevant\s*)?(?:experience|exp)',
        r'experience\s*:\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)'
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
    return 0.0


def extract_degree(text: str) -> str:
    degrees = [
        "Ph.D.", "PhD", "Master of Science", "M.Sc.", "MS in", "M.S.",
        "Bachelor of Science", "B.Sc.", "B.S.", "Bachelor of Engineering", "B.E.", "B.Tech",
        "Diploma in Computer Science", "Associate Degree"
    ]
    for deg in degrees:
        if re.search(r'\b' + re.escape(deg) + r'\b', text, re.IGNORECASE):
            return deg
    return "Bachelor's Degree (General)"


def detect_university(text: str, universities: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Detects which local university is mentioned in the resume text.
    """
    text_lower = text.lower()
    for uni in universities:
        uni_name = uni["university_name"].lower()
        # Direct phrase match
        if uni_name in text_lower:
            return uni
        
        # Abbreviation or acronym match (e.g. "UIT", "YTU", "MIT")
        words = uni_name.split()
        if len(words) > 1:
            acronym = "".join([w[0] for w in words if w not in ("of", "and", "the", "for")])
            if len(acronym) >= 3 and re.search(r'\b' + re.escape(acronym) + r'\b', text_lower):
                return uni

    return None


def extract_skills_from_text(text: str, master_skills: List[str]) -> List[str]:
    """
    Matches master skills dictionary against candidate resume text.
    Uses regex word boundaries to prevent substring false-positives.
    """
    detected = set()
    text_clean = text.lower()
    
    for skill in master_skills:
        skill_clean = skill.strip().lower()
        if not skill_clean:
            continue
        
        # Exact word boundary matching (handles special symbols like C++, C#, .NET)
        escaped = re.escape(skill_clean)
        # For C++ or C# ensure boundary works
        pattern = r'(?<!\w)' + escaped + r'(?!\w)'
        if re.search(pattern, text_clean):
            detected.add(skill)

    return sorted(list(detected))


def calculate_jaccard_similarity(set_a: set, set_b: set) -> float:
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return intersection / union if union > 0 else 0.0


def calculate_text_similarity(doc1: str, doc2: str) -> float:
    """
    Computes TF-IDF-inspired cosine similarity between two text documents.
    """
    words1 = re.findall(r'\b[a-zA-Z0-9_-]{2,}\b', doc1.lower())
    words2 = re.findall(r'\b[a-zA-Z0-9_-]{2,}\b', doc2.lower())

    if not words1 or not words2:
        return 0.0

    counts1 = {}
    for w in words1:
        counts1[w] = counts1.get(w, 0) + 1

    counts2 = {}
    for w in words2:
        counts2[w] = counts2.get(w, 0) + 1

    vocab = set(counts1.keys()).union(set(counts2.keys()))
    dot = sum(counts1.get(w, 0) * counts2.get(w, 0) for w in vocab)
    norm1 = sum(v ** 2 for v in counts1.values()) ** 0.5
    norm2 = sum(v ** 2 for v in counts2.values()) ** 0.5

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot / (norm1 * norm2)


def evaluate_university_pedigree(university_id: Optional[int], 
                                 target_discipline: str, 
                                 uni_programs: List[Dict[str, Any]], 
                                 tier: str = "Tier 2") -> float:
    """
    Calculates the Institutional Pedigree Score (0.0 - 100.0) based on
    the university's rating in the specific engineering track.
    """
    if not university_id:
        return 50.0  # Neutral baseline for unspecified institution

    # Find program rating for the target discipline
    rating = 3.0
    for prog in uni_programs:
        if prog.get("university_id") == university_id and prog.get("engineering_track") == target_discipline:
            rating = float(prog.get("program_rating", 3.0))
            break

    # Scale 1.0 - 5.0 rating to 20 - 90
    base_score = (rating / 5.0) * 85.0

    # Tier bonus
    tier_bonus = 15.0 if tier == "Tier 1" else (8.0 if tier == "Tier 2" else 0.0)
    final_uni_score = min(100.0, base_score + tier_bonus)

    return round(final_uni_score, 2)


def evaluate_candidate(resume_text: str,
                       job_posting: Dict[str, Any],
                       master_skills: List[str],
                       universities: List[Dict[str, Any]],
                       uni_programs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Full pipeline to evaluate incoming candidate resume against a job vacancy.
    """
    # 1. Contact & Info Extraction
    email = extract_email(resume_text)
    phone = extract_phone(resume_text)
    years_exp = extract_years_experience(resume_text)
    degree = extract_degree(resume_text)
    matched_uni = detect_university(resume_text, universities)

    # 2. Skill Extraction
    extracted_skills = extract_skills_from_text(resume_text, master_skills)

    # Parse job required skills
    req_skills_raw = job_posting.get("required_skills", "")
    if isinstance(req_skills_raw, str):
        job_skills = [s.strip() for s in req_skills_raw.split(",") if s.strip()]
    else:
        job_skills = req_skills_raw

    # Skill match score calculation
    job_skills_lower = {s.lower() for s in job_skills}
    extracted_skills_lower = {s.lower() for s in extracted_skills}

    matched_job_skills = [s for s in job_skills if s.lower() in extracted_skills_lower]
    missing_job_skills = [s for s in job_skills if s.lower() not in extracted_skills_lower]

    if job_skills:
        skill_coverage = len(matched_job_skills) / len(job_skills)
    else:
        skill_coverage = 0.5

    jaccard_sim = calculate_jaccard_similarity(job_skills_lower, extracted_skills_lower)
    skill_match_score = round(((skill_coverage * 0.7) + (jaccard_sim * 0.3)) * 100.0, 2)

    # 3. University Pedigree Evaluation
    target_discipline = job_posting.get("target_discipline", "Software Engineering")
    uni_id = matched_uni["id"] if matched_uni else None
    uni_tier = matched_uni.get("reputation_tier", "Tier 2") if matched_uni else "Tier 2"
    uni_score = evaluate_university_pedigree(uni_id, target_discipline, uni_programs, uni_tier)

    # 4. Text & Contextual Similarity
    job_desc = f"{job_posting.get('title', '')} {job_posting.get('department', '')} {' '.join(job_skills)}"
    text_sim = calculate_text_similarity(job_desc, resume_text)
    text_sim_score = round(text_sim * 100.0, 2)

    # 5. Composite Total Fit Score (0.0 - 100.0)
    # 55% Technical Skill Match + 25% University Pedigree + 20% Contextual Text Similarity
    total_fit = (
        0.55 * skill_match_score +
        0.25 * uni_score +
        0.20 * text_sim_score
    )
    total_fit_score = round(total_fit, 2)

    # Initial recommendation status
    status = "Screened" if total_fit_score >= 65.0 else "Applied"

    return {
        "email": email or "applicant@example.com",
        "phone": phone or "N/A",
        "degree": degree,
        "years_experience": years_exp,
        "university_id": uni_id,
        "university_name": matched_uni["university_name"] if matched_uni else "Other / International",
        "university_score": uni_score,
        "extracted_skills": extracted_skills,
        "matched_job_skills": matched_job_skills,
        "missing_job_skills": missing_job_skills,
        "skill_match_score": skill_match_score,
        "text_similarity_score": text_sim_score,
        "total_fit_score": total_fit_score,
        "status": status
    }
