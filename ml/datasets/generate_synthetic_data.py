"""
Synthetic Student Attendance & Academic Risk Data Generator
Generates realistic multi-factor student profiles with balanced risk classes.
"""

import os
import csv
import random
import math

def generate_student_record(student_num: int, target_risk: str) -> dict:
    """
    Generates a realistic student record conditioned on the target risk category.
    Includes natural variance and noise to prevent trivial linearly separable shortcuts.
    """
    if target_risk == "LOW":
        # High attendance, few absences, good grades
        overall_attendance = round(random.uniform(85.0, 100.0), 2)
        recent_absence_streak = random.choices([0, 1, 2], weights=[0.80, 0.17, 0.03])[0]
        late_arrivals_count = random.choices([0, 1, 2, 3], weights=[0.60, 0.25, 0.12, 0.03])[0]
        subject_min_attendance = round(max(70.0, overall_attendance - random.uniform(2.0, 12.0)), 2)
        subject_attendance_std = round(random.uniform(1.0, 6.0), 2)
        internal_exam_score = round(random.uniform(70.0, 98.0), 2)
        assignment_completion_rate = round(random.uniform(85.0, 100.0), 2)
        trend_slope = round(random.uniform(-0.15, 0.40), 3)

    elif target_risk == "MEDIUM":
        # Borderline attendance (70% - 84%), moderate tardiness or slight decline
        overall_attendance = round(random.uniform(72.0, 84.9), 2)
        recent_absence_streak = random.choices([0, 1, 2, 3], weights=[0.35, 0.40, 0.20, 0.05])[0]
        late_arrivals_count = random.choices([1, 2, 3, 4, 5], weights=[0.25, 0.35, 0.25, 0.10, 0.05])[0]
        subject_min_attendance = round(max(55.0, overall_attendance - random.uniform(5.0, 18.0)), 2)
        subject_attendance_std = round(random.uniform(4.0, 12.0), 2)
        internal_exam_score = round(random.uniform(50.0, 75.0), 2)
        assignment_completion_rate = round(random.uniform(65.0, 85.0), 2)
        trend_slope = round(random.uniform(-0.40, 0.20), 3)

    elif target_risk == "HIGH":
        # At-risk attendance (55% - 71%), multiple recent absences, low internal marks
        overall_attendance = round(random.uniform(55.0, 71.9), 2)
        recent_absence_streak = random.choices([1, 2, 3, 4], weights=[0.20, 0.45, 0.25, 0.10])[0]
        late_arrivals_count = random.choices([2, 3, 4, 5, 6, 7], weights=[0.15, 0.25, 0.30, 0.15, 0.10, 0.05])[0]
        subject_min_attendance = round(max(40.0, overall_attendance - random.uniform(8.0, 22.0)), 2)
        subject_attendance_std = round(random.uniform(6.0, 16.0), 2)
        internal_exam_score = round(random.uniform(35.0, 58.0), 2)
        assignment_completion_rate = round(random.uniform(45.0, 68.0), 2)
        trend_slope = round(random.uniform(-0.65, 0.05), 3)

    else:  # CRITICAL
        # Severe attendance failure (<55%), chronic absences, failing internal marks
        overall_attendance = round(random.uniform(25.0, 54.9), 2)
        recent_absence_streak = random.choices([2, 3, 4, 5], weights=[0.10, 0.35, 0.35, 0.20])[0]
        late_arrivals_count = random.choices([3, 4, 5, 6, 8, 10], weights=[0.10, 0.20, 0.30, 0.20, 0.10, 0.10])[0]
        subject_min_attendance = round(max(10.0, overall_attendance - random.uniform(10.0, 25.0)), 2)
        subject_attendance_std = round(random.uniform(8.0, 20.0), 2)
        internal_exam_score = round(random.uniform(15.0, 45.0), 2)
        assignment_completion_rate = round(random.uniform(15.0, 50.0), 2)
        trend_slope = round(random.uniform(-0.90, -0.10), 3)

    # Compute a continuous risk score (0 to 100) based on weighted risk index with slight noise
    # Lower attendance/scores = higher risk score
    raw_risk = (
        (100.0 - overall_attendance) * 0.40
        + (recent_absence_streak / 5.0 * 100.0) * 0.20
        + min(100.0, (late_arrivals_count / 8.0 * 100.0)) * 0.10
        + (100.0 - internal_exam_score) * 0.15
        + (100.0 - assignment_completion_rate) * 0.10
        + max(0.0, -trend_slope * 50.0) * 0.05
    )
    # Add minor gaussian noise
    noise = random.gauss(0, 1.8)
    risk_score = round(max(0.0, min(100.0, raw_risk + noise)), 1)

    return {
        "student_id": f"STU-{1000 + student_num}",
        "overall_attendance_pct": overall_attendance,
        "recent_absence_streak": recent_absence_streak,
        "late_arrivals_count": late_arrivals_count,
        "subject_min_attendance": subject_min_attendance,
        "subject_attendance_std": subject_attendance_std,
        "internal_exam_score": internal_exam_score,
        "assignment_completion_rate": assignment_completion_rate,
        "trend_slope": trend_slope,
        "risk_score": risk_score,
        "risk_level": target_risk,
    }


def generate_dataset(output_path: str, samples_per_class: int = 1000, seed: int = 42):
    random.seed(seed)
    categories = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    records = []
    
    student_counter = 1
    for category in categories:
        for _ in range(samples_per_class):
            record = generate_student_record(student_counter, category)
            records.append(record)
            student_counter += 1

    # Shuffle dataset
    random.shuffle(records)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    fieldnames = [
        "student_id",
        "overall_attendance_pct",
        "recent_absence_streak",
        "late_arrivals_count",
        "subject_min_attendance",
        "subject_attendance_std",
        "internal_exam_score",
        "assignment_completion_rate",
        "trend_slope",
        "risk_score",
        "risk_level",
    ]

    with open(output_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"Generated {len(records)} balanced student records saved to {output_path}")


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_csv = os.path.join(current_dir, "student_risk_dataset.csv")
    generate_dataset(target_csv, samples_per_class=1000, seed=42)
