from typing import Dict, List


REQUIRED_EVIDENCE = {
    "therapy": ["dri", "therapy_primary", "drug_nutrient", "fct"],
    "recommendation": ["dri", "fct"],
    "comparison": [],  # flexible, depends on query
    "general": ["therapy_primary", "dri", "biochemical", "other"],
}


def check_coverage(intent: str, evidence_summary: Dict[str, int]) -> Dict[str, List[str]]:
    required = REQUIRED_EVIDENCE.get(intent, [])
    if not required:
        return {"missing": [], "required": required}
    missing = [e for e in required if evidence_summary.get(e, 0) == 0]
    return {"missing": missing, "required": required}
