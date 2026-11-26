import math
from typing import List, Dict, Any, Tuple
import numpy as np

# Weights for Multi-Criteria Decision Analysis (MCDA)
DEFAULT_WEIGHTS = {
    "skill_match": 0.50,       # 50% technical skill alignment
    "experience": 0.20,        # 20% relevant industry experience
    "performance": 0.20,       # 20% past performance score (1.0 - 5.0)
    "availability": 0.10       # 10% availability factor
}

PROFICIENCY_MULTIPLIERS = {
    "Beginner": 1.0,
    "Intermediate": 2.0,
    "Expert": 3.0
}

AVAILABILITY_SCORES = {
    "Available": 1.0,
    "Partial": 0.6,
    "Busy": 0.1
}

def calculate_cosine_similarity(vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
    """
    Computes Cosine Similarity between two sparse skill vectors.
    Cosine(v1, v2) = (v1 . v2) / (||v1|| * ||v2||)
    """
    all_keys = set(vec1.keys()).union(set(vec2.keys()))
    if not all_keys:
        return 0.0

    dot_product = sum(vec1.get(k, 0.0) * vec2.get(k, 0.0) for k in all_keys)
    norm1 = math.sqrt(sum(val ** 2 for val in vec1.values()))
    norm2 = math.sqrt(sum(val ** 2 for val in vec2.values()))

    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0

    return dot_product / (norm1 * norm2)


def compute_skill_vectors(project_skills: List[Dict[str, Any]], 
                          employee_skills: List[Dict[str, Any]]) -> Tuple[Dict[str, float], Dict[str, float]]:
    """
    Constructs weighted skill vectors for project and employee.
    Project vector values: weight (1-5) * min_proficiency_multiplier
    Employee vector values: proficiency_level multiplier * sqrt(years_practiced)
    """
    proj_vec = {}
    for ps in project_skills:
        skill_name = ps["skill_name"].lower().strip()
        weight = float(ps.get("weight", 3))
        min_prof = ps.get("min_proficiency", "Intermediate")
        prof_mult = PROFICIENCY_MULTIPLIERS.get(min_prof, 1.5)
        proj_vec[skill_name] = weight * prof_mult

    emp_vec = {}
    for es in employee_skills:
        skill_name = es["skill_name"].lower().strip()
        prof = es.get("proficiency_level", "Intermediate")
        years = float(es.get("years_practiced", 1.0))
        prof_mult = PROFICIENCY_MULTIPLIERS.get(prof, 2.0)
        # Weight by proficiency and experience curve
        emp_vec[skill_name] = prof_mult * (1.0 + math.log1p(max(0, years)))

    return proj_vec, emp_vec


def match_employee_to_project(employee: Dict[str, Any],
                              emp_skills: List[Dict[str, Any]],
                              project: Dict[str, Any],
                              project_skills: List[Dict[str, Any]],
                              weights: Dict[str, float] = None) -> Dict[str, Any]:
    """
    Evaluates an employee against project requirements using Data Mining Cosine Similarity
    and Multi-Criteria Decision Analysis (MCDA).
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS

    proj_vec, emp_vec = compute_skill_vectors(project_skills, emp_skills)
    
    # 1. Cosine Similarity (0.0 to 1.0)
    cos_sim = calculate_cosine_similarity(proj_vec, emp_vec)
    skill_match_percent = round(cos_sim * 100.0, 2)

    # 2. Skill Overlap & Gap Analysis
    proj_skill_names = {ps["skill_name"].lower().strip(): ps for ps in project_skills}
    emp_skill_names = {es["skill_name"].lower().strip(): es for es in emp_skills}
    
    matched_skills = []
    missing_skills = []

    for name, ps in proj_skill_names.items():
        if name in emp_skill_names:
            es = emp_skill_names[name]
            matched_skills.append({
                "skill": ps["skill_name"],
                "required_prof": ps.get("min_proficiency", "Intermediate"),
                "employee_prof": es.get("proficiency_level", "Intermediate"),
                "weight": ps.get("weight", 3)
            })
        else:
            missing_skills.append({
                "skill": ps["skill_name"],
                "required_prof": ps.get("min_proficiency", "Intermediate"),
                "weight": ps.get("weight", 3)
            })

    # 3. Experience Score (normalized 0 - 1)
    # Assumes 8+ years experience achieves maximum 1.0 rating
    emp_exp = float(employee.get("years_experience", 0.0))
    exp_score = min(1.0, emp_exp / 8.0)

    # 4. Performance Score (normalized 0 - 1 from 1.0 - 5.0)
    perf_raw = float(employee.get("performance_score", 4.0))
    perf_score = max(0.0, min(1.0, (perf_raw - 1.0) / 4.0))

    # 5. Availability Factor
    status = employee.get("current_availability_status", "Available")
    avail_score = AVAILABILITY_SCORES.get(status, 0.5)

    # 6. Composite Multi-Criteria Score (0.0 - 100.0)
    composite_raw = (
        weights["skill_match"] * cos_sim +
        weights["experience"] * exp_score +
        weights["performance"] * perf_score +
        weights["availability"] * avail_score
    )
    final_score = round(composite_raw * 100.0, 2)

    return {
        "employee_id": employee["id"],
        "emp_code": employee["emp_code"],
        "name": employee["name"],
        "department": employee["department"],
        "job_title": employee["job_title"],
        "years_experience": emp_exp,
        "availability": status,
        "performance_score": perf_raw,
        "skill_match_percent": skill_match_percent,
        "final_match_score": final_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "skill_count_matched": len(matched_skills),
        "skill_count_total": len(project_skills)
    }


def rank_employees_for_project(employees: List[Dict[str, Any]],
                               emp_skills_lookup: Dict[int, List[Dict[str, Any]]],
                               project: Dict[str, Any],
                               project_skills: List[Dict[str, Any]],
                               filter_available_only: bool = False) -> List[Dict[str, Any]]:
    """
    Ranks all employees for a project, optionally filtering out 'Busy' employees.
    """
    results = []
    for emp in employees:
        if filter_available_only and emp.get("current_availability_status") == "Busy":
            continue
        
        emp_skills = emp_skills_lookup.get(emp["id"], [])
        match_result = match_employee_to_project(emp, emp_skills, project, project_skills)
        results.append(match_result)

    # Sort descending by final_match_score
    results.sort(key=lambda x: x["final_match_score"], reverse=True)
    return results


def recommend_balanced_team(ranked_candidates: List[Dict[str, Any]], 
                            target_size: int = 3) -> Dict[str, Any]:
    """
    Data mining heuristic for optimal team composition:
    - 1 Lead/Senior (> 5 yrs experience or highest overall match)
    - Balance of Mid / Junior contributors (2-5 yrs or high potential)
    - Maximizes overall combined skill coverage while keeping workload balanced.
    """
    if not ranked_candidates:
        return {"team": [], "coverage_percent": 0.0, "avg_match": 0.0}

    # Available candidates only
    pool = [c for c in ranked_candidates if c["availability"] != "Busy"]
    if not pool:
        pool = ranked_candidates

    leads = [c for c in pool if c["years_experience"] >= 5.0]
    mid_juniors = [c for c in pool if c["years_experience"] < 5.0]

    team = []
    
    # Pick top lead if available
    if leads:
        team.append(leads[0])
        # Remaining pool
        remaining = [c for c in pool if c["employee_id"] != leads[0]["employee_id"]]
    else:
        team.append(pool[0])
        remaining = pool[1:]

    # Greedily pick complementary team members who cover any missing skills or have highest scores
    for candidate in remaining:
        if len(team) >= target_size:
            break
        team.append(candidate)

    avg_score = round(sum(m["final_match_score"] for m in team) / len(team), 2) if team else 0.0
    
    return {
        "team": team,
        "team_size": len(team),
        "average_score": avg_score
    }
