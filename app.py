"""Local web server for the Mirai Handbook RAG Assistant website."""

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from rag_system import BASE_DIR, HandbookRAG

STATIC_DIR = BASE_DIR / "static"
rag = HandbookRAG()

ASSESSMENT_QUESTIONS = [
    {
        "id": "Q1",
        "topic": "Attendance & Exam Eligibility",
        "question": "I have 72% attendance this semester. How many attendance marks will I receive, and am I eligible to appear for the final examination?",
    },
    {
        "id": "Q2",
        "topic": "Medical Leave Submission",
        "question": "Within how many days after recovery must a student submit supporting documents for Medical Leave? What happens if the documents are submitted after this period?",
    },
    {
        "id": "Q3",
        "topic": "Campus Facilities (Pool & Squash)",
        "question": "What is the monthly subscription fee for using the campus swimming pool and indoor squash court?",
    },
    {
        "id": "Q4",
        "topic": "New Student Club Rules",
        "question": "What minimum percentage of batch-student support is required to propose a new student club, and which authority reviews the proposal first?",
    },
    {
        "id": "Q5",
        "topic": "Campus Wi-Fi Password",
        "question": "What is the default WPA2 password for the Mirai_Student_5G campus Wi-Fi network?",
    },
]


def get_assessment_results():
    """Run all 5 assessment questions through the live RAG engine."""
    items = []
    for item in ASSESSMENT_QUESTIONS:
        res = rag.answer(item["question"], top_k=5, use_llm=False)
        items.append({
            "id": item["id"],
            "topic": item["topic"],
            **res,
        })
    return items


class HandbookHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=HTTPStatus.OK):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = (STATIC_DIR / "index.html").read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/health":
            self.send_json({
                "status": "ok",
                "corpus": rag.corpus_path.name,
                "pages_indexed": len(rag.chunks),
                "policy_pages": [c["page"] for c in rag.chunks if c["is_policy"]],
            })
            return

        if self.path == "/api/assessment":
            self.send_json({"items": get_assessment_results()})
            return

        if self.path == "/api/policies":
            policies = [
                {
                    "page": c["page"],
                    "section": c["section"],
                    "body": c["body"],
                }
                for c in rag.chunks
                if c["is_policy"]
            ]
            self.send_json({"policies": policies})
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self):
        if self.path != "/api/query":
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            self.send_json({"error": "Invalid JSON request body."}, status=HTTPStatus.BAD_REQUEST)
            return

        query = str(body.get("query", "")).strip()
        if not query:
            self.send_json({"error": "Please enter a question."}, status=HTTPStatus.BAD_REQUEST)
            return

        result = rag.answer(query, top_k=5)
        self.send_json(result)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), HandbookHandler)
    print(f"Handbook RAG Website running at http://127.0.0.1:{port}")
    server.serve_forever()
