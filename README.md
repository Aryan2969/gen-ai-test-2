# Mirai Academic & Hostel Handbook RAG System

A clean, zero-dependency Retrieval-Augmented Generation (RAG) project built in Python for `mirai_academic_and_hostel_handbook_50p.pdf` (50 pages).

## How the Pipeline Works
1. **Load & Clean (`load_handbook`)**: Reads all 50 pages (from `data/mirai_handbook_50p.json`, `.txt`, or a `.pdf` via `pypdf`), strips repetitive headers/footers, and separates real `SECTION` policy pages (`7, 18, 24, 38, 45`) from generic template pages.
2. **Vectorize & Rank (`HandbookRAG.retrieve`)**: Builds unigram + bigram **TF-IDF vectors** for every page and ranks them against the student's question using **Cosine Similarity** + keyword coverage.
3. **Grounding Check (`_is_grounded`)**: Checks similarity and topic-word overlap before answering. If a topic is missing from all 50 pages (such as swimming pool fees or Wi-Fi passwords), the system **abstains** instead of guessing.
4. **Answer Generation (`answer`)**: Formats a grounded, page-cited answer locally (or calls Gemini if `GEMINI_API_KEY` is set).

## Project Files
- `rag_system.py` — Core RAG engine & CLI
- `evaluate.py` — Automated test runner for Assessment Questions Q1–Q5
- `app.py` & `static/index.html` — Local web interface (`http://127.0.0.1:8000`)
- `scripts/prepare_corpus.py` & `data/mirai_handbook_50p.json` — 50-page handbook dataset

## How to Run
```bash
# 1. Run Assessment Questions Q1 - Q5
python3 evaluate.py

# 2. Ask a custom question from terminal
python3 rag_system.py "I have 72% attendance this semester. How many attendance marks will I receive?"

# 3. Start the Web UI (open http://127.0.0.1:8000)
python3 app.py
```

## Assessment Questions & Answers

**Q1. I have 72% attendance this semester. How many attendance marks will I receive, and am I eligible to appear for the final examination?**  
**Ans:** You will receive **4 marks** (60%–74.99% tier), and you are **DEBARRED (not eligible)** for the final exam because 72% is below the mandatory 75% minimum (unless condoned via an approved medical exemption buffer up to 15%). *(Page 7, Section 3.4)*

**Q2. Within how many days after recovery must a student submit supporting documents for Medical Leave? What happens if the documents are submitted after this period?**  
**Ans:** Supporting documents must be submitted to the Campus Manager within **7 days of recovery**. Late submissions are **not accepted under any circumstances**, and the absence is treated as an unauthorized absence counting against attendance with zero relaxation. *(Page 24, Section 7.1)*

**Q3. What is the monthly subscription fee for using the campus swimming pool and indoor squash court?**  
**Ans:** **Not specified in the handbook.** No policy or fee table in the 50-page PDF mentions a swimming pool or indoor squash court.

**Q4. What minimum percentage of batch-student support is required to propose a new student club, and which authority reviews the proposal first?**  
**Ans:** At least **40% batch-student support** is required, and the **Faculty Coordinator** reviews the proposal first before forwarding it to Management. *(Page 38, Section 10.2)*

**Q5. What is the default WPA2 password for the Mirai_Student_5G campus Wi-Fi network?**  
**Ans:** **Not specified in the handbook.** No Wi-Fi credentials or network passwords exist in the 50-page PDF.

