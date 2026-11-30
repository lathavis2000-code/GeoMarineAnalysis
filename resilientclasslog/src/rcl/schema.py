"""Shared constants and the log schema."""
GRADES = ["K-2", "3-5", "6-8", "9-12"]
SUBJECTS = ["math", "ELA", "science", "social_studies", "arts", "SPED_inclusion", "CTE"]
TASKS = ["lesson_prep", "differentiation", "practice_generation", "brainstorming",
         "feedback", "assessment", "foundational_skill_work"]
AI_USERS = ["none", "teacher", "student", "both"]
POLICIES = ["ban", "neutral", "mandate"]
STUDENT_AI = ("student", "both")

DISCLAIMER = ("SYNTHETIC DATA. Research prototype, not validated. No real student data. "
              "No claim about real-world AI effects on learning.")
DISCLAIMER_SHORT = ("SYNTHETIC DATA | research prototype | not validated | no real student data | "
                    "no claim about real-world AI effects on learning")

LOG_COLUMNS = [
    "log_id", "classroom_id", "district_id", "week", "grade_band", "subject", "class_size",
    "iep_share", "ai_user", "task_type", "time_saved_min", "understanding",
    "understanding_change", "district_policy", "testing_pressure", "prep_deficit",
    "device_access", "assessment_mode", "bad_episode", "failure_logged", "days_to_recover",
    "new_workflow_trial", "data_origin",
]
CELL_KEYS = ["task_type", "subject", "grade_band"]
