"""
Medical Terminology Validator
Whitelisted medical terms to detect hallucinated terminology.
"""

from typing import Set, List
import re

# Curated set of valid medical terms
# This is a subset - real implementation would use medical dictionaries/ontologies
VALID_MEDICAL_TERMS: Set[str] = {
    # Common conditions
    "diabetes", "hypertension", "hypotension", "ckd", "chronic kidney disease",
    "acute kidney injury", "aki", "hepatotoxicity", "nephrotoxicity",
    "gastrointestinal bleeding", "gi bleeding", "cardiovascular", "renal",
    "hepatic", "cardiac", "pulmonary", "neurological",
    
    # Organ systems
    "liver", "kidney", "heart", "lung", "brain", "stomach", "intestine",
    "pancreas", "spleen", "gallbladder", "bladder",
    
    # Lab tests
    "ast", "alt", "creatinine", "egfr", "bun", "inr", "glucose",
    "hemoglobin", "hematocrit", "platelet", "wbc", "rbc",
    "serum creatinine", "blood pressure", "blood sugar",
    
    # Drug classes
    "nsaid", "ace inhibitor", "arb", "beta blocker", "calcium channel blocker",
    "diuretic", "statin", "anticoagulant", "antiplatelet", "ppi",
    "ssri", "snri", "antidepressant", "antihypertensive", "antidiabetic",
    "opioid", "analgesic", "antipyretic", "corticosteroid", "antibiotic",
    
    # Mechanisms
    "glutathione", "glutathione depletion", "prostaglandin", "prostaglandin inhibition",
    "cox inhibition", "cox-1", "cox-2", "renal perfusion", "glomerular filtration",
    "hepatic metabolism", "cyp450", "cytochrome p450",
    
    # Risk terms
    "overdose", "toxicity", "contraindication", "adverse effect", "drug interaction",
    "therapeutic duplication", "cumulative dose", "cumulative exposure",
    
    # Clinical terms
    "monitoring", "titration", "dose adjustment", "discontinuation",
    "contraindicated", "caution", "warning", "risk factor",
    
    # Symptoms
    "abdominal pain", "nausea", "vomiting", "dizziness", "headache",
    "melena", "hematemesis", "dyspepsia", "edema",
    
    # Patient factors
    "age", "weight", "renal function", "hepatic function", "pregnancy",
    "breastfeeding", "elderly", "pediatric", "geriatric",
}

# Known hallucinated/invalid terms (from user feedback)
KNOWN_INVALID_TERMS: Set[str] = {
    "hyperaldosteric",
    "hyperalderic",
    "altitude in blood sugar",
    "altitude sugar",
    "hyperaldosteric blood sugar",
}


def is_valid_medical_term(term: str) -> bool:
    """
    Checks if a term is in the valid medical terminology set.
    
    Args:
        term: Medical term (case-insensitive)
    
    Returns:
        True if valid, False if unknown
    """
    return term.lower().strip() in VALID_MEDICAL_TERMS


def is_known_hallucination(term: str) -> bool:
    """
    Checks if a term is a known hallucination.
    
    Args:
        term: Term to check
    
    Returns:
        True if known invalid term
    """
    return term.lower().strip() in KNOWN_INVALID_TERMS


def extract_medical_terms(text: str) -> List[str]:
    """
    Extracts potential medical terms from text.
    Uses heuristics to identify medical-sounding phrases.
    
    Args:
        text: Input text
    
    Returns:
        List of potential medical terms
    """
    # Simple heuristic: words/phrases that:
    # - Are 5+ characters
    # - Contain medical-sounding patterns (e.g., end in -osis, -itis, -pathy, etc.)
    # - Or are multi-word compound terms with "blood", "renal", "hepatic", etc.
    
    # Extract individual words and 2-3 word phrases
    terms = []
    
    # Single words (5+ chars, alphabetic, potential medical terms)
    words = re.findall(r'\b[a-z]{5,}\b', text.lower())
    terms.extend(words)
    
    # Two-word phrases with medical keywords
    medical_keywords = ['blood', 'renal', 'hepatic', 'cardiac', 'liver', 'kidney']
    for keyword in medical_keywords:
        pattern = rf'\b{keyword}\s+\w+\b|\b\w+\s+{keyword}\b'
        matches = re.findall(pattern, text.lower())
        terms.extend(matches)
    
    return list(set(terms))  # Remove duplicates


def scan_for_hallucinations(text: str) -> Dict[str, any]:
    """
    Scans text for potential hallucinated medical terms.
    
    Args:
        text: Text to scan (e.g., full report JSON as string)
    
    Returns:
        {
            "has_hallucinations": bool,
            "known_invalid_terms": list of known bad terms found,
            "suspicious_terms": list of unknown terms that might be hallucinations,
            "severity": "none" | "low" | "high"
        }
    """
    # Check for known invalid terms first
    known_invalid_found = []
    for invalid_term in KNOWN_INVALID_TERMS:
        if invalid_term in text.lower():
            known_invalid_found.append(invalid_term)
    
    # Extract and check medical-sounding terms
    extracted_terms = extract_medical_terms(text)
    suspicious_terms = []
    
    for term in extracted_terms:
        if not is_valid_medical_term(term):
            # Filter out common non-medical words that might be extracted
            common_words = {'patient', 'report', 'analysis', 'system', 'recommendations',
                           'clinical', 'medical', 'safety', 'review', 'assessment',
                           'generated', 'healthcare', 'provider', 'treatment'}
            if term not in common_words and len(term) > 6:
                suspicious_terms.append(term)
    
    # Determine severity
    if known_invalid_found:
        severity = "high"
        has_hallucinations = True
    elif len(suspicious_terms) > 5:
        severity = "low"  # Might be false positives
        has_hallucinations = True
    else:
        severity = "none"
        has_hallucinations = bool(suspicious_terms)
    
    return {
        "has_hallucinations": has_hallucinations,
        "known_invalid_terms": known_invalid_found,
        "suspicious_terms": suspicious_terms[:10],  # Limit to top 10
        "severity": severity
    }
