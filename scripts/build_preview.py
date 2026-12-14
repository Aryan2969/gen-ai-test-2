"""Build a standalone preview.html that runs completely in-browser with zero server."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import get_assessment_results, rag

BASE_DIR = Path(__file__).resolve().parent.parent
INDEX_HTML = (BASE_DIR / "static" / "index.html").read_text(encoding="utf-8")

ASSESSMENT_DATA = get_assessment_results()
POLICY_DATA = [
    {"page": c["page"], "section": c["section"], "body": c["body"]}
    for c in rag.chunks
    if c["is_policy"]
]
ALL_CHUNKS = [
    {
        "page": c["page"],
        "section": c["section"],
        "is_policy": c["is_policy"],
        "body": c["body"],
    }
    for c in rag.chunks
]

OFFLINE_JS = f"""
  <script>
    const EMBEDDED_HEALTH = {{
      pages_indexed: {len(rag.chunks)},
      policy_pages: {json.dumps([c["page"] for c in rag.chunks if c["is_policy"]])}
    }};
    const EMBEDDED_ASSESSMENT = {json.dumps(ASSESSMENT_DATA, ensure_ascii=False)};
    const EMBEDDED_POLICIES = {json.dumps(POLICY_DATA, ensure_ascii=False)};
    const EMBEDDED_CHUNKS = {json.dumps(ALL_CHUNKS, ensure_ascii=False)};

    const STOPWORDS = new Set([
      "a","an","and","are","as","at","be","by","for","from","has","have","how","i","if","in","is","it",
      "may","must","my","not","of","on","or","per","shall","should","that","the","their","this","to",
      "under","was","what","when","where","which","who","will","with","you","your","am","get","receive",
      "appear","appears","happens","happen","using","use","student","students","campus","university",
      "handbook","policy","many","much","first","new","minimum","required","period","days","day",
      "semester","can","do","does","me","there","any","enough","about","tell","rule"
    ]);
    const SYNONYMS = {{
      exam: ["examination", "final", "debarred"],
      examination: ["exam", "final", "debarred"],
      attendance: ["debarred", "marks", "eligibility", "weightage"],
      medical: ["illness", "recovery", "prescription", "discharge"],
      club: ["batch", "coordinator", "proposal"],
      wifi: ["wi-fi", "wpa2", "password", "network"],
      "wi-fi": ["wifi", "wpa2", "password", "network"],
      pool: ["swimming"],
      squash: ["court", "indoor"],
      fee: ["dues", "late", "rs"]
    }};

    function singular(w) {{
      return (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) ? w.slice(0, -1) : w;
    }}
    function tokenizeJS(text) {{
      const raw = text.toLowerCase().match(/[a-z0-9]+(?:[_-][a-z0-9]+)*%?/g) || [];
      const out = [];
      for (const word of raw) {{
        const parts = [word];
        if (word.includes("_") || word.includes("-")) parts.push(...word.split(/[_-]/));
        for (let p of parts) {{
          if (p.length > 1 && !STOPWORDS.has(p)) {{
            p = singular(p);
            if (!STOPWORDS.has(p)) out.push(p);
          }}
        }}
      }}
      return out;
    }}
    function makeTermsJS(text) {{
      const w = tokenizeJS(text);
      const pairs = [];
      for (let i = 0; i < w.length - 1; i++) pairs.push(w[i] + "_" + w[i + 1]);
      return w.concat(pairs);
    }}
    function findMatchesJS(words, pageSet) {{
      const seen = new Set();
      const matched = [];
      for (const w of words) {{
        if (seen.has(w)) continue;
        seen.add(w);
        const opts = [w, ...(SYNONYMS[w] || []).map(singular)];
        if (opts.some(o => pageSet.has(o))) matched.push(w);
      }}
      return matched;
    }}

    // Build TF-IDF index in-browser
    const docFreq = {{}};
    const docTermsList = EMBEDDED_CHUNKS.map(ch => {{
      const terms = makeTermsJS(ch.section + " " + ch.body);
      new Set(terms).forEach(t => {{ docFreq[t] = (docFreq[t] || 0) + 1; }});
      return terms;
    }});
    const idfMap = {{}};
    Object.entries(docFreq).forEach(([t, c]) => {{
      idfMap[t] = Math.log((EMBEDDED_CHUNKS.length + 1) / (c + 1)) + 1;
    }});
    function makeVecJS(terms) {{
      const counts = {{}};
      terms.forEach(t => {{ counts[t] = (counts[t] || 0) + 1; }});
      const vec = {{}};
      let sq = 0;
      Object.entries(counts).forEach(([t, c]) => {{
        if (idfMap[t]) {{
          const v = (1 + Math.log(c)) * idfMap[t];
          vec[t] = v;
          sq += v * v;
        }}
      }});
      return [vec, Math.sqrt(sq) || 1];
    }}
    const docVecs = docTermsList.map(makeVecJS);

    function answerOffline(query) {{
      const qWords = tokenizeJS(query);
      const [qVec, qLen] = makeVecJS(makeTermsJS(query));
      const results = EMBEDDED_CHUNKS.map((ch, idx) => {{
        const [dVec, dLen] = docVecs[idx];
        let dot = 0;
        for (const [t, v] of Object.entries(qVec)) if (dVec[t]) dot += v * dVec[t];
        const cosine = dot / (qLen * dLen);
        const pageSet = new Set(tokenizeJS(ch.section + " " + ch.body));
        const matched = findMatchesJS(qWords, pageSet);
        const cov = matched.length / Math.max(new Set(qWords).size, 1);
        const score = cosine * (ch.is_policy ? 1.25 : 0.7) + 0.05 * cov;
        return {{
          page: ch.page,
          section: ch.section,
          is_policy: ch.is_policy,
          body: ch.body,
          score: Number(score.toFixed(4)),
          cosine_sim: Number(cosine.toFixed(4)),
          matched_terms: matched
        }};
      }}).sort((a, b) => b.score - a.score).slice(0, 5);

      const top = results[0];
      const topicWords = Array.from(new Set(qWords)).filter(w => !/^\\d+%?$/.test(w));
      const topSet = top ? new Set(tokenizeJS(top.section + " " + top.body)) : new Set();
      const matchedTopic = findMatchesJS(topicWords, topSet);
      const grounded = Boolean(
        top && top.is_policy && topicWords.length > 0 &&
        top.cosine_sim >= 0.08 &&
        matchedTopic.length / topicWords.length >= 0.34 &&
        matchedTopic.length >= Math.min(2, topicWords.length)
      );

      if (!grounded) {{
        return {{
          query,
          answered: false,
          confidence: "insufficient",
          mode: "browser-grounded-abstention",
          answer: `Not specified in the handbook. No matching policy was found in the ${{EMBEDDED_CHUNKS.length}} pages of mirai_academic_and_hostel_handbook_50p.pdf.`,
          citations: [],
          retrieved: results
        }};
      }}

      const cite = `[Page ${{top.page}} | ${{top.section}}]`;
      let ansText = top.body.split("\\n").map(l => l.trim()).filter(l => l && !l.toUpperCase().startsWith("SECTION ")).join(" ") + " " + cite;
      const m = query.match(/(\\d+(?:\\.\\d+)?)\\s*(?:%|percent)/i);
      if (m && top.body.toLowerCase().includes("attendance") && top.body.toLowerCase().includes("debarred")) {{
        const pct = parseFloat(m[1]);
        const marks = pct >= 90 ? 10 : pct >= 80 ? 8 : pct >= 75 ? 6 : pct >= 60 ? 4 : 0;
        const status = pct >= 75
          ? "You meet the 75% minimum and are eligible for the Final Exam."
          : pct >= 60
            ? "This is below the 75% minimum, so you are DEBARRED from the End-Semester Final Exam unless an approved medical exemption (up to 15%) covers the gap."
            : "This is below the 75% minimum, so you are DEBARRED from the End-Semester Final Exam. Even a 15% medical exemption would not reach 75%.";
        ansText = `With ${{pct}}% attendance you get ${{marks}} marks. ${{status}} ${{cite}}`;
      }}

      return {{
        query,
        answered: true,
        confidence: top.cosine_sim >= 0.2 ? "high" : "medium",
        mode: "browser-local-rag",
        answer: ansText,
        citations: [{{ page: top.page, section: top.section, text: top.body }}],
        retrieved: results
      }};
    }}

    // Override fetch so index.html works both over HTTP and directly via file://
    const origFetch = window.fetch.bind(window);
    window.fetch = async function(url, opts) {{
      if (window.location.protocol !== "file:") {{
        return origFetch(url, opts);
      }}
      if (url === "/api/health") return {{ json: async () => EMBEDDED_HEALTH }};
      if (url === "/api/assessment") return {{ json: async () => ({{ items: EMBEDDED_ASSESSMENT }}) }};
      if (url === "/api/policies") return {{ json: async () => ({{ policies: EMBEDDED_POLICIES }}) }};
      if (url === "/api/query") {{
        const body = JSON.parse(opts.body);
        return {{ json: async () => answerOffline(body.query || "") }};
      }}
      return origFetch(url, opts);
    }};
  </script>
"""

# Inject OFFLINE_JS right before the existing <script> tag in static/index.html
marker = "  <script>\n    const QUICK_TOPICS"
assert marker in INDEX_HTML, "Expected script marker in static/index.html"
out_html = INDEX_HTML.replace(marker, OFFLINE_JS + "\n" + marker, 1)
out_path = BASE_DIR / "preview.html"
out_path.write_text(out_html, encoding="utf-8")
print(f"Generated standalone {out_path}")
