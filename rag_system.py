"""
Mirai School of Technology - Handbook RAG System

Steps:
1. Load the handbook pages (.json, .txt or .pdf)
2. Remove header/footer text
3. Make TF-IDF vectors and find the best pages using cosine similarity
4. If the best page does not match the question, say "not specified"
5. Otherwise answer from that page (or use Gemini if an API key is set)
"""

import json
import math
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CORPUS = BASE_DIR / "data" / "mirai_handbook_50p.json"
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

# common words that don't help in searching
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "how", "i", "if", "in", "is", "it", "may", "must", "my", "not",
    "of", "on", "or", "per", "shall", "should", "that", "the", "their", "this",
    "to", "under", "was", "what", "when", "where", "which", "who", "will",
    "with", "you", "your", "am", "get", "receive", "appear", "appears",
    "happens", "happen", "using", "use", "student", "students", "campus",
    "university", "handbook", "policy", "many", "much", "first", "new",
    "minimum", "required", "period", "days", "day", "semester",
    "can", "do", "does", "me", "there", "any", "enough", "about", "tell", "rule",
}

# lines found on template pages (pages with no real rules)
TEMPLATE_LINES = [
    "establishes the baseline operational procedures, governance standards, and quality",
    "teams are required to conduct periodic reviews of system state",
    "No external assumptions or unverified parameters may be substituted for the",
]

# students and the handbook may use different words for the same thing
SYNONYMS = {
    "exam": ["examination", "final", "debarred"],
    "examination": ["exam", "final", "debarred"],
    "attendance": ["debarred", "marks", "eligibility", "weightage"],
    "medical": ["illness", "recovery", "prescription", "discharge"],
    "club": ["batch", "coordinator", "proposal"],
    "wifi": ["wi-fi", "wpa2", "password", "network"],
    "wi-fi": ["wifi", "wpa2", "password", "network"],
    "pool": ["swimming"],
    "squash": ["court", "indoor"],
    "fee": ["dues", "late", "rs"],
}


def make_singular(word):
    """clubs -> club, fees -> fee"""
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text):
    """Break text into lowercase words and remove stopwords."""
    tokens = []
    for word in re.findall(r"[a-z0-9]+(?:[_\-][a-z0-9]+)*%?", text.lower()):
        parts = [word]
        # also split words like mirai_student_5g
        if "_" in word or "-" in word:
            parts += re.split(r"[_-]", word)

        for part in parts:
            if len(part) > 1 and part not in STOPWORDS:
                part = make_singular(part)
                if part not in STOPWORDS:
                    tokens.append(part)
    return tokens


def find_matches(words, page_words):
    """Return the question words (or their synonyms) that are on the page."""
    matched = []
    for word in dict.fromkeys(words):  # removes duplicates, keeps order
        options = [word]
        for synonym in SYNONYMS.get(word, []):
            options.append(make_singular(synonym))

        if any(option in page_words for option in options):
            matched.append(word)
    return matched


def is_policy_page(text):
    """True if the page has real rules and is not just a template page."""
    if re.search(r"SECTION\s+\d+(?:\.\d+)*\s*:", text, re.IGNORECASE):
        return True

    hits = 0
    for line in TEMPLATE_LINES:
        if line.lower() in text.lower():
            hits += 1
    return hits < 2


def get_section_title(text):
    """Get the SECTION or MODULE heading (used in citations)."""
    patterns = [
        r"SECTION\s+\d+(?:\.\d+)*\s*:\s*[^\n]+",
        r"CHAPTER\s+\d+\s*\|\s*MODULE\s+\d+\.\d+\s*:\s*[^\n]+",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    return "Handbook Policy"


def extract_body(text, page_num):
    """Remove the page header, footer and compliance note."""
    body_lines = []
    after_divider = False

    for line in text.splitlines():
        stripped = line.strip()
        if len(stripped) >= 10 and set(stripped) == {"="}:
            after_divider = True
        elif after_divider and not line.startswith(f"Page {page_num} of "):
            body_lines.append(line)

    body = "\n".join(body_lines).strip() or text.strip()
    body = re.sub(r"Operational Compliance Note \(Ref-[^)]+\):.*$", "", body,
                  flags=re.DOTALL | re.IGNORECASE)
    return body.strip()


def read_pages(path):
    """Read the file and return a list of {"page": .., "text": ..}."""
    file_type = path.suffix.lower()

    if file_type == ".json":
        return json.loads(path.read_text(encoding="utf-8"))

    if file_type == ".pdf":
        try:
            import pypdf
        except ImportError:
            raise ImportError("Install pypdf first: pip install pypdf")
        reader = pypdf.PdfReader(str(path))
        return [{"page": i, "text": page.extract_text() or ""}
                for i, page in enumerate(reader.pages, start=1)]

    # text file: split on "Document Page X of Y" or form feed
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"(?=Document Page \d+ of \d+)|\x0c", text)
    parts = [p.strip() for p in parts if p.strip()]

    pages = []
    for i, part in enumerate(parts, start=1):
        # use the page number written on the page, if there is one
        match = re.match(r"Document Page (\d+) of \d+", part)
        number = int(match.group(1)) if match else i
        pages.append({"page": number, "text": part})
    return pages


def load_handbook(corpus_path=DEFAULT_CORPUS):
    """Load all pages and keep the information we need for each."""
    path = Path(corpus_path)
    if not path.exists():
        raise FileNotFoundError(f"Corpus file not found: {path}")

    chunks = []
    for item in read_pages(path):
        page_num = int(item["page"])
        text = item["text"]
        chunks.append({
            "page": page_num,
            "section": get_section_title(text),
            "is_policy": is_policy_page(text),
            "body": extract_body(text, page_num),
            "full_text": text,
        })
    return chunks


class HandbookRAG:

    def __init__(self, corpus_path=DEFAULT_CORPUS):
        self.corpus_path = Path(corpus_path)
        self.chunks = load_handbook(self.corpus_path)
        self.idf = {}
        self.doc_vectors = []
        self.build_index()

    def make_terms(self, text):
        """Single words + word pairs (like medical_leave)."""
        words = tokenize(text)
        pairs = [a + "_" + b for a, b in zip(words, words[1:])]
        return words + pairs

    def make_vector(self, terms):
        """TF-IDF vector and its length."""
        vector = {}
        for term, count in Counter(terms).items():
            if term in self.idf:
                vector[term] = (1 + math.log(count)) * self.idf[term]
        length = math.sqrt(sum(v * v for v in vector.values())) or 1.0
        return vector, length

    def build_index(self):
        all_terms = []
        doc_count = Counter()
        for chunk in self.chunks:
            terms = self.make_terms(chunk["section"] + " " + chunk["body"])
            all_terms.append(terms)
            doc_count.update(set(terms))

        total = len(self.chunks)
        for term, count in doc_count.items():
            self.idf[term] = math.log((total + 1) / (count + 1)) + 1

        self.doc_vectors = [self.make_vector(terms) for terms in all_terms]

    def retrieve(self, query, top_k=5):
        """Return the top_k pages for the question."""
        query_words = tokenize(query)
        query_vector, query_length = self.make_vector(self.make_terms(query))

        results = []
        for chunk, (doc_vector, doc_length) in zip(self.chunks, self.doc_vectors):
            dot = sum(value * doc_vector.get(term, 0) for term, value in query_vector.items())
            cosine = dot / (query_length * doc_length)

            page_words = set(tokenize(chunk["section"] + " " + chunk["body"]))
            matched = find_matches(query_words, page_words)
            coverage = len(matched) / max(len(set(query_words)), 1)

            # real policy pages get a boost
            weight = 1.25 if chunk["is_policy"] else 0.7
            score = cosine * weight + 0.05 * coverage

            results.append({
                "page": chunk["page"],
                "section": chunk["section"],
                "is_policy": chunk["is_policy"],
                "body": chunk["body"],
                "score": round(score, 4),
                "cosine_sim": round(cosine, 4),
                "coverage": round(coverage, 3),
                "matched_terms": matched,
            })

        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:top_k]

    def is_grounded(self, query, hit):
        """Check that the page really talks about the question."""
        if hit is None or not hit["is_policy"]:
            return False

        # numbers like 72% are not topic words
        topic_words = [w for w in dict.fromkeys(tokenize(query))
                       if not re.fullmatch(r"\d+%?", w)]
        if not topic_words:
            return False

        page_words = set(tokenize(hit["section"] + " " + hit["body"]))
        matched = find_matches(topic_words, page_words)

        # need 2 matching words (only 1 if the question has just 1 topic word)
        return (hit["cosine_sim"] >= 0.08
                and len(matched) / len(topic_words) >= 0.34
                and len(matched) >= min(2, len(topic_words)))

    def ask_gemini(self, query, chunks):
        """Use Gemini if GEMINI_API_KEY is set, else return None."""
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None

        context = "\n\n".join(
            f"[Page {c['page']} | {c['section']}]\n{c['body']}" for c in chunks[:3]
        )
        prompt = (
            "Answer the student's question using ONLY the handbook excerpts below. "
            "If the answer is not in the excerpts, say it is not specified in the handbook. "
            "Always mention the Page number.\n\n"
            f"Excerpts:\n{context}\n\nQuestion: {query}"
        )
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               f"{GEMINI_MODEL}:generateContent")
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as error:
            print(f"Gemini failed, using local answer instead: {error}", file=sys.stderr)
            return None

    def local_answer(self, query, hit):
        """Make an answer directly from the page."""
        body = hit["body"]
        cite = f"[Page {hit['page']} | {hit['section']}]"

        # attendance marks calculation (Section 3.4)
        match = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", query, re.IGNORECASE)
        if match and "attendance" in body.lower() and "debarred" in body.lower():
            percent = float(match.group(1))
            if percent > 100:
                return f"Attendance cannot be more than 100%. {cite}"

            if percent >= 90:
                marks = 10
            elif percent >= 80:
                marks = 8
            elif percent >= 75:
                marks = 6
            elif percent >= 60:
                marks = 4
            else:
                marks = 0

            if percent >= 75:
                status = "You meet the 75% minimum and are eligible for the Final Exam."
            elif percent >= 60:  # 75 - 15 (medical exemption buffer)
                status = ("This is below the 75% minimum, so you are DEBARRED from the "
                          "End-Semester Final Exam unless an approved medical exemption "
                          "(up to 15%) covers the gap.")
            else:
                status = ("This is below the 75% minimum, so you are DEBARRED from the "
                          "End-Semester Final Exam. Even a 15% medical exemption would "
                          "not reach 75%.")
            return f"With {percent:g}% attendance you get {marks} marks. {status} {cite}"

        # for all other questions, show the text of the section
        lines = []
        for line in body.splitlines():
            line = line.strip()
            if line and not line.upper().startswith("SECTION "):
                lines.append(line)
        return " ".join(lines) + " " + cite

    def answer(self, query, top_k=5, use_llm=True):
        """Retrieve -> check -> answer."""
        retrieved = self.retrieve(query, top_k)
        top = retrieved[0] if retrieved else None

        if not self.is_grounded(query, top):
            return {
                "query": query,
                "answered": False,
                "confidence": "insufficient",
                "mode": "grounded-abstention",
                "answer": (f"Not specified in the handbook. No matching policy was found "
                           f"in the {len(self.chunks)} pages of {self.corpus_path.name}."),
                "citations": [],
                "retrieved": retrieved,
            }

        text = self.ask_gemini(query, retrieved) if use_llm else None
        if text:
            mode = "gemini-rag"
            used = retrieved[:3]  # Gemini sees 3 pages, so cite all 3
        else:
            text = self.local_answer(query, top)
            mode = "local-extractive-rag"
            used = [top]

        return {
            "query": query,
            "answered": True,
            "confidence": "high" if top["cosine_sim"] >= 0.2 else "medium",
            "mode": mode,
            "answer": text,
            "citations": [{"page": c["page"], "section": c["section"], "text": c["body"]}
                          for c in used],
            "retrieved": retrieved,
        }


def main():
    rag = HandbookRAG()

    # question given in the command line
    if len(sys.argv) > 1:
        result = rag.answer(" ".join(sys.argv[1:]))
        print(f"\n[{result['confidence'].upper()} | {result['mode']}]")
        print(result["answer"])
        return

    print(f"Loaded {len(rag.chunks)} pages. Type a question (or 'exit' to quit):")
    while True:
        question = input("\nAsk> ").strip()
        if question.lower() in ("exit", "quit"):
            break
        if not question:  # empty Enter should not close the program
            continue
        result = rag.answer(question)
        print(f"[{result['confidence'].upper()}] {result['answer']}")


if __name__ == "__main__":
    main()