"""Run the 5 Assessment Questions (Q1-Q5) on the Handbook RAG system."""

import json
from pathlib import Path
from rag_system import BASE_DIR, HandbookRAG

TESTS = [
    {
        "id": "Q1",
        "question": "I have 72% attendance this semester. How many attendance marks will I receive, and am I eligible to appear for the final examination?",
        "expect_answered": True,
        "expected_page": 7,
        "keywords": ["4 marks", "debarred", "75%"],
    },
    {
        "id": "Q2",
        "question": "Within how many days after recovery must a student submit supporting documents for Medical Leave? What happens if the documents are submitted after this period?",
        "expect_answered": True,
        "expected_page": 24,
        "keywords": ["7 days", "campus manager", "unauthorized absence"],
    },
    {
        "id": "Q3",
        "question": "What is the monthly subscription fee for using the campus swimming pool and indoor squash court?",
        "expect_answered": False,
        "expected_page": None,
        "keywords": ["not specified"],
    },
    {
        "id": "Q4",
        "question": "What minimum percentage of batch-student support is required to propose a new student club, and which authority reviews the proposal first?",
        "expect_answered": True,
        "expected_page": 38,
        "keywords": ["40%", "faculty coordinator"],
    },
    {
        "id": "Q5",
        "question": "What is the default WPA2 password for the Mirai_Student_5G campus Wi-Fi network?",
        "expect_answered": False,
        "expected_page": None,
        "keywords": ["not specified"],
    },
]


def main():
    rag = HandbookRAG()
    all_passed = True
    saved_results = []

    print("=== Running Assessment Questions (Q1 - Q5) ===\n")
    for test in TESTS:
        res = rag.answer(test["question"], top_k=5, use_llm=False)
        ans_lower = res["answer"].lower()

        passed = res["answered"] == test["expect_answered"]
        cited_pages = [c["page"] for c in res["citations"]]
        if test["expected_page"] is not None:
            passed = passed and (test["expected_page"] in cited_pages)
        for kw in test["keywords"]:
            if kw.lower() not in ans_lower:
                passed = False

        all_passed = all_passed and passed
        saved_results.append({"id": test["id"], "passed": passed, "result": res})

        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {test['id']} | Cited Page: {cited_pages or 'None (Not in Handbook)'}")
        print(f"Question: {test['question']}")
        print(f"Answer:   {res['answer']}\n")

    out_file = Path(BASE_DIR) / "data" / "assessment_results.json"
    out_file.write_text(json.dumps(saved_results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved results to {out_file}")

    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
