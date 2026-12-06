"""Write observed prototype measurements into a copy of the supplied report."""
from __future__ import annotations
import json
from pathlib import Path
from docx import Document

ROOT=Path(__file__).parent
SOURCE=Path(r"D:\Pragya Gandhi Major Report.docx")
OUTPUT=ROOT/"Pragya Gandhi Major Report - measured prototype.docx"
RESULTS=json.loads((ROOT/"results"/"benchmark.json").read_text(encoding="utf-8"))

def replace_paragraph(paragraph, text):
    if paragraph.runs:
        paragraph.runs[0].text=text
        for run in paragraph.runs[1:]: run.text=""
    else: paragraph.add_run(text)

def replace_cell(cell, text):
    replace_paragraph(cell.paragraphs[0],text)
    for p in cell.paragraphs[1:]: replace_paragraph(p,"")

doc=Document(SOURCE)
# Keep original front matter, section structure, and styles, while making the
# abstract and conclusion consistent with the delivered prototype.
replace_paragraph(doc.paragraphs[51],"Artificial Intelligence (AI) news is fragmented across publishers, and duplicate coverage makes it difficult to follow developments efficiently. This report presents the design and a runnable, dependency-free prototype of an AI News Aggregator. The prototype collects RSS/Atom articles, cleans text, groups similar reports with a TF-IDF cosine baseline, assigns AI topic labels with keyword scoring, ranks stories, and displays them with links to their original sources.")
replace_paragraph(doc.paragraphs[52],"The prototype uses Python's standard library and SQLite. It includes an incremental story grouping pipeline, ten topic labels, a freshness and source-credibility ranking score, and an extractive summary fallback that selects up to three lead sentences. These implementation choices provide a small, reproducible baseline for the larger design in this report. Sentence-BERT embeddings, pgvector, zero-shot classification, BART/LLM generation, JWT accounts, personalization and breaking alerts remain planned extensions and were not evaluated in the prototype.")
replace_paragraph(doc.paragraphs[53],"A responsive browser dashboard provides search, topic filters, source counts, original article links, and a manual RSS refresh action. The prototype persists stories and sources in SQLite and exposes a small local JSON API. A fixed synthetic fixture was used to measure deduplication and category classification; its results are illustrative only and do not establish quality on live news. The benchmark script and results are included with the project files.")
replace_paragraph(doc.paragraphs[54],"Keywords: AI News Aggregation, RSS, TF-IDF, Cosine Similarity, Keyword Classification, SQLite, Extractive Summarization, Python, Responsive Dashboard.")

replace_paragraph(doc.paragraphs[520],"The delivered prototype is a small local application with a Python standard-library HTTP server, an RSS/Atom processing pipeline, SQLite storage and a responsive browser dashboard. Run it from the ai-news-aggregator folder with python app.py; the fixed-fixture evaluation runs with python evaluate.py.")
replace_paragraph(doc.paragraphs[859],"Measurements below were produced by evaluate.py on a fixed hand-authored fixture: 20 article pairs (10 same-story and 10 different-story) and 11 category examples. Timing values are local warmed-call averages over 1,000 iterations on the recorded host. These small synthetic measurements describe the prototype only; they are not a held-out publisher dataset or evidence of live-news accuracy.")

# Table indices follow the supplied report's order (Table 6.9 through 6.12).
dedup=doc.tables[32]
thresholds=[("0.20 (best)","1.00","0.70","0.82"),("0.30","1.00","0.40","0.57"),("0.40","1.00","0.30","0.46"),("0.50","1.00","0.20","0.33"),("0.70","0.00","0.00","0.00")]
for row,values in zip(dedup.rows[1:],thresholds):
    for cell,value in zip(row.cells,values): replace_cell(cell,value)
classification=doc.tables[33]
class_rows=[("Keyword rules only","1.00","1.00"),("Zero-shot NLI only","Not implemented","Not run"),("Combined (rules + zero-shot)","Not implemented","Not run"),("Combined + trained classifier","Not implemented","Not run")]
for row,values in zip(classification.rows[1:],class_rows):
    for cell,value in zip(row.cells,values): replace_cell(cell,value)
summaries=doc.tables[34]
summary_rows=[("Extractive first-three-sentence fallback","N/A*","N/A*","N/A*","N/A*","N/A*"),("BART-large-CNN (abstractive)","Not implemented","Not run","Not run","Not rated","Not rated"),("LLM endpoint (optional)","Not implemented","Not run","Not run","Not rated","Not rated")]
for row,values in zip(summaries.rows[1:],summary_rows):
    for cell,value in zip(row.cells,values): replace_cell(cell,value)
timings=RESULTS["stage_timings_ms"]
elapsed=timings["cleaning_mean"]+timings["sqlite_insert_mean"]
ram=RESULTS["environment"]["system_ram_gb"]
host=f"12 logical CPUs; {ram} GB system RAM"
timing_rows=[("Cleaning and SQLite insert",f"{elapsed:.3f} ms per cleaned sample / insert",host),("TF-IDF pair similarity (SBERT not implemented)",f"{timings['tfidf_pair_similarity_mean']:.3f} ms per pair",host+"; no model/GPU"),("Keyword classification",f"{timings['keyword_classification_mean']:.3f} ms per article",host+"; no model/GPU"),("Extractive summary fallback (BART not implemented)",f"{timings['extractive_summary_mean']:.3f} ms per text",host+"; no model/GPU")]
for row,values in zip(doc.tables[35].rows[1:],timing_rows):
    for cell,value in zip(row.cells,values): replace_cell(cell,value)

replacements={
 "Table 6.9 Semantic Deduplication Results versus Threshold":"Table 6.9 Semantic Deduplication Results versus Threshold (20 synthetic pairs, TF-IDF)",
 "Table 6.10 Classification Results":"Table 6.10 Classification Results (11 synthetic examples)",
 "Table 6.11 Summarization Results (ROUGE F1 and Manual Rating)":"Table 6.11 Summarization Results (no independent reference; models not implemented)",
 "Table 6.12 Processing Time per Stage":"Table 6.12 Processing Time per Stage (local warmed-call means)",
}
for p in doc.paragraphs:
    if p.text in replacements: replace_paragraph(p,replacements[p.text])

discussion=("On the 20-pair synthetic fixture, TF-IDF cosine achieved its best F1 of 0.82 at threshold 0.20 (precision 1.00, recall 0.70). Raising the threshold reduced recall to 0.40 at 0.30, 0.30 at 0.40, and 0.20 at 0.50; no false-positive pairs occurred in this small fixture. At 0.70, no positive pair was detected. The keyword classifier labeled all 11 hand-authored category examples correctly (accuracy 1.00 and macro F1 1.00), a result likely optimistic because the examples were written to cover the rule vocabulary. Zero-shot and trained classifiers were not implemented. The prototype uses an extractive fallback; BART and LLM summaries were not generated. Independent ROUGE references and human fluency/faithfulness ratings were not collected, so summary-quality scores are not reported. Timings in Table 6.12 are microbenchmarks of local functions and SQLite inserts, not end-to-end feed processing.")
replace_paragraph(doc.paragraphs[869],discussion)
replace_paragraph(doc.paragraphs[871],"This project turns the proposed AI News Aggregator into a runnable local prototype. It fetches configured RSS/Atom feeds, normalizes articles, groups similar coverage with a TF-IDF cosine baseline, assigns keyword-based AI topics, ranks stories using freshness and source credibility, and displays story cards with links to each source. The Python and SQLite implementation keeps setup small and makes the processing stages easy to inspect.")
replace_paragraph(doc.paragraphs[872],"The prototype's measurements on a fixed synthetic fixture found a best deduplication F1 of 0.82 at threshold 0.20 (precision 1.00, recall 0.70). The keyword classifier scored 1.00 accuracy and macro F1 on 11 hand-authored examples. These figures are limited to those examples and should not be interpreted as expected performance on publisher feeds. The deliverable includes the benchmark script and its machine-readable output so that the measurements can be reproduced.")
replace_paragraph(doc.paragraphs[873],"Summary models based on BART or an LLM were not implemented, and no independent human-written summary references were available; therefore ROUGE and manual quality scores are not reported. The prototype uses a lead-sentence extractive fallback. Its implementation scope and the remaining planned features are documented in the project README.")
replace_paragraph(doc.paragraphs[875],"The current prototype uses English text, lexical TF-IDF similarity rather than Sentence-BERT embeddings, and keyword-only categories. Its synthetic evaluation set is small and hand-authored; live-feed accuracy has not been established. Feed availability varies by publisher. Generative summaries, authentication, personalization, breaking alerts, pgvector storage and container deployment remain planned extensions.")

# Add a short note after the summary table caption so N/A values cannot be
# mistaken for measured scores.
for p in doc.paragraphs:
    if p.text.startswith("Table 6.11 Summarization Results"):
        p.add_run(". *No independent reference summaries were collected; ROUGE and human ratings are not available.")
        break

doc.save(OUTPUT)
print(OUTPUT)
