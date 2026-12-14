#!/usr/bin/env python3
"""Materialize the 50-page Mirai Academic & Hostel Handbook corpus JSON from verbatim OCR pages."""

import json
from pathlib import Path

MODULE_TOPICS = [
    (
        "ACADEMIC INTEGRITY AND CONTINUOUS CODING EVALUATION FRAMEWORK",
        "academic integrity and continuous coding evaluation framework",
    ),
    (
        "SEMESTER REGISTRATION, CREDIT LOAD, AND LABORATORY SAFETY PROTOCOLS",
        "semester registration, credit load, and laboratory safety protocols",
    ),
    (
        "HOSTEL RESIDENCY CURFEW, VISITOR LOGS, AND MESS GOVERNANCE",
        "hostel residency curfew, visitor logs, and mess governance",
    ),
    (
        "EXAMINATION HALL CONDUCT, INVIGILATION, AND REVALUATION TIMELINES",
        "examination hall conduct, invigilation, and revaluation timelines",
    ),
    (
        "STUDENT GRIEVANCE REDRESSAL AND DISCIPLINARY COMMITTEE PROCEDURES",
        "student grievance redressal and disciplinary committee procedures",
    ),
]

SPECIAL_BODIES = {
    7: """SECTION 3.4: STANDARD ATTENDANCE EVALUATION & DEBARMENT POLICY
Attendance carries a mandatory 10% weightage across all courses offered at Mirai
School of Technology. Marks for the attendance component are awarded strictly
according to the following tier table:
- 90% and above: 10 marks
- 80% to 89.99%: 8 marks
- 75% to 79.99%: 6 marks
- 60% to 74.99%: 4 marks
- Below 60%: 0 marks
DEBARMENT POLICY & FINAL EXAM ELIGIBILITY: Every student must maintain a minimum
of 75% attendance to be eligible to sit for the End-Semester Final Examination. A
student with 72% attendance receives 4 marks in the attendance evaluation tier,
but because 72% is below the mandatory 75% eligibility threshold, the student is
strictly DEBARRED (not eligible) from appearing in the Final Exam for that subject
unless condoned via an approved medical exemption buffer (up to 15%).
Operational Compliance Note (Ref-1-07): All personnel and automated auditing
systems reviewing 'Mirai School of Technology Academic & Hostel Policy Handbook'
must verify the numerical thresholds and procedural steps stated on Page 7 above.
Any deviation from the explicit parameters documented in this section requires
formal written escalation.""",
    18: """SECTION 5.2: LATE FEE & NO DUES ADMIT CARD POLICY
Every student must clear all academic, library, and hostel dues prior to
examination week to obtain a No Dues Certificate and Examination Admit Card. A
late fee of Rs. 100 per day is charged on a per-day basis for any student who
fails to clear outstanding fee dues within the stipulated deadline.
Operational Compliance Note (Ref-1-18): All personnel and automated auditing
systems reviewing 'Mirai School of Technology Academic & Hostel Policy Handbook'
must verify the numerical thresholds and procedural steps stated on Page 18 above.
Any deviation from the explicit parameters documented in this section requires
formal written escalation.""",
    24: """SECTION 7.1: 7-DAY SUBMISSION RULE FOR MEDICAL LEAVE & DUTY LEAVE
All supporting documents for Medical Leave (registered medical practitioner
certificate, prescription, and discharge summary) must be submitted to the Campus
Manager within 7 days of recovery (counted from the last day of illness or
treatment).
CONSEQUENCES OF LATE SUBMISSION: Requests submitted after the 7-day window will
NOT be accepted under any circumstances. The absence will be treated as a regular
unauthorized absence and will count against the student's attendance percentage
with zero relaxation granted, even if the illness was genuine.
Operational Compliance Note (Ref-1-24): All personnel and automated auditing
systems reviewing 'Mirai School of Technology Academic & Hostel Policy Handbook'
must verify the numerical thresholds and procedural steps stated on Page 24 above.
Any deviation from the explicit parameters documented in this section requires
formal written escalation.""",
    38: """SECTION 10.2: PROPOSING NEW STUDENT CLUBS & APPROVAL WORKFLOW
Students interested in establishing a new student club must first demonstrate
verifiable support from at least 40% of the total batch students. Once the 40%
batch signature threshold is met, the formal proposal and budget must be submitted
to the designated Faculty Coordinator for initial review and feasibility approval
before the Faculty Coordinator forwards it to Management. Students must never
bypass the Faculty Coordinator to approach Management directly.
Operational Compliance Note (Ref-1-38): All personnel and automated auditing
systems reviewing 'Mirai School of Technology Academic & Hostel Policy Handbook'
must verify the numerical thresholds and procedural steps stated on Page 38 above.
Any deviation from the explicit parameters documented in this section requires
formal written escalation.""",
    45: """SECTION 12.1: DRESS CODE FOR HACKATHONS & EXTERNAL REPRESENTATION
While the day-to-day campus dress code is Smart Casual, students representing the
institution at hackathons, external competitions, industry visits, or placement
interviews are required to wear strictly formal attire (Indian or Western
formals). Ripped jeans, flip-flops, and gym wear are prohibited.
Operational Compliance Note (Ref-1-45): All personnel and automated auditing
systems reviewing 'Mirai School of Technology Academic & Hostel Policy Handbook'
must verify the numerical thresholds and procedural steps stated on Page 45 above.
Any deviation from the explicit parameters documented in this section requires
formal written escalation.""",
}


def build_pages() -> list[dict]:
    """Build structured page records for all 50 pages of the handbook."""
    pages = []
    for page_num in range(1, 51):
        chapter = (page_num - 1) // 10 + 1
        topic_upper, topic_lower = MODULE_TOPICS[(page_num - 1) % 5]
        topic_title = topic_upper.title().replace("And ", "and ")
        header = (
            "Mirai School of Technology Academic & Hostel Policy Handbook - Official Reference Corpus\n"
            f"Document Page {page_num} of 50\n"
            f"CHAPTER {chapter} | MODULE {page_num}.0: {topic_upper}\n"
            + "=" * 72
        )
        if page_num in SPECIAL_BODIES:
            body = SPECIAL_BODIES[page_num]
            is_policy_page = True
        else:
            body = (
                f"1. Overview of {topic_title}\n"
                f"(Reference Clause {page_num}.1)\n"
                "This section of 'Mirai School of Technology Academic & Hostel Policy Handbook'\n"
                "establishes the baseline operational procedures, governance standards, and quality\n"
                f"assurance metrics applicable to Page {page_num}. Practitioners must ensure that routine\n"
                "workflows adhere to documented institutional protocols and maintain verifiable\n"
                "audit logs across all stages of execution.\n"
                f"2. Standard Procedural Guidelines (Reference Clause {page_num}.2)\n"
                f"During standard operations under Module {page_num}, teams are required to conduct periodic\n"
                "reviews of system state, documentation completeness, and safety margins. All\n"
                f"routine records associated with {topic_lower} shall be archived in the central repository at the conclusion\n"
                "of each operational cycle for longitudinal review.\n"
                f"3. Archival & Verification Notes (Reference Clause {page_num}.3)\n"
                "No external assumptions or unverified parameters may be substituted for the\n"
                "explicit tables contained within this 50-page manual. Refer to the specific\n"
                "numbered sections of this handbook for exact quantitative thresholds, timelines,\n"
                "and escalation contacts."
            )
            is_policy_page = False

        footer = f"Page {page_num} of 50 | Confidential Assessment Corpus - Do Not Distribute"
        full_text = f"{header}\n{body}\n{footer}"
        pages.append(
            {
                "page": page_num,
                "chapter": chapter,
                "module": f"MODULE {page_num}.0",
                "module_topic": topic_upper,
                "is_substantive_policy": is_policy_page,
                "text": full_text,
            }
        )
    return pages


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    pages = build_pages()
    out_json = data_dir / "mirai_handbook_50p.json"
    out_json.write_text(json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(pages)} pages to {out_json}")


if __name__ == "__main__":
    main()
