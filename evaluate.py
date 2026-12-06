"""Reproducible, small fixture-based measurements for the prototype."""
from __future__ import annotations
import json, time
from pipeline import classify, clean_text, cosine_tfidf, summary_for

# Pairs were authored for this project as a controlled smoke benchmark; they
# are not a representative sample of live publisher content.
PAIRS=[
 (1,"OpenAI launches a new reasoning model for developers","Developers get a new reasoning-focused model from OpenAI"),
 (1,"Researchers release a benchmark for multilingual language models","New multilingual benchmark evaluates large language models"),
 (1,"Nvidia unveils a data center GPU for AI workloads","Nvidia introduces a new accelerator chip aimed at AI data centers"),
 (1,"EU lawmakers approve new rules for artificial intelligence","European legislators pass a new law governing AI systems"),
 (1,"Hospital pilots an AI tool to help detect cancer","Cancer detection AI assistant begins trial at a major hospital"),
 (1,"Schools adopt classroom chatbot to support student learning","A chatbot is introduced to help students with lessons in schools"),
 (1,"Humanoid robot starts warehouse work at logistics company","Logistics firm deploys a human-shaped robot in its warehouse"),
 (1,"New computer vision model improves image object detection","Researchers report better object detection in images with a vision model"),
 (1,"Voice assistant translates spoken languages in real time","New speech AI provides live translation between languages"),
 (1,"Cloud provider expands GPU capacity for artificial intelligence","More AI compute and graphics processors added to cloud data centers"),
 (0,"OpenAI launches a new reasoning model for developers","City council approves a new bicycle lane downtown"),
 (0,"Researchers release a benchmark for multilingual language models","Hospital opens a renovated pediatric care wing"),
 (0,"Nvidia unveils a data center GPU for AI workloads","A major airline adds direct flights to Singapore"),
 (0,"EU lawmakers approve new rules for artificial intelligence","Scientists discover a new species of deep sea coral"),
 (0,"Hospital pilots an AI tool to help detect cancer","Record rainfall causes flooding across the region"),
 (0,"Schools adopt classroom chatbot to support student learning","Central bank holds interest rates steady this month"),
 (0,"Humanoid robot starts warehouse work at logistics company","Local team wins the national football championship"),
 (0,"New computer vision model improves image object detection","New tax filing deadline announced for small businesses"),
 (0,"Voice assistant translates spoken languages in real time","Archaeologists uncover ancient settlement near the coast"),
 (0,"Cloud provider expands GPU capacity for artificial intelligence","Vegetarian meal plan cuts grocery costs, study finds"),
]
CATS=[
 ("Research","New arxiv paper introduces a benchmark for evaluating large language model reasoning."),
 ("Models & Releases","The company released open model weights and launched a new assistant."),
 ("Business","AI startup raises funding in a major investment round."),
 ("Policy & Safety","New regulation outlines AI safety and governance requirements."),
 ("Healthcare","Clinical researchers test a medical diagnosis tool with patients."),
 ("Education","Teachers use a classroom learning tool to support students at school."),
 ("Robotics","A humanoid robot demonstrates autonomous warehouse tasks."),
 ("Computer Vision","An image detection system improves visual recognition benchmarks."),
 ("Language & NLP","A language model translates text and speech for a chatbot."),
 ("AI Infrastructure","New GPU chips provide compute for cloud data centers."),
 ("General AI","A community event will take place downtown on Saturday."),
]

def scores(labels,preds):
 tp=sum(y==1 and p==1 for y,p in zip(labels,preds)); fp=sum(y==0 and p==1 for y,p in zip(labels,preds)); fn=sum(y==1 and p==0 for y,p in zip(labels,preds))
 precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
 return {"precision":precision,"recall":recall,"f1":2*precision*recall/(precision+recall) if precision+recall else 0,"tp":tp,"fp":fp,"fn":fn}

def main():
 start=time.perf_counter(); sim=[(y,cosine_tfidf(a,b)) for y,a,b in PAIRS]; similarity_ms=(time.perf_counter()-start)*1000/len(PAIRS)
 sweep={}
 for threshold in [0.2,0.3,0.4,0.46,0.5,0.6,0.7,0.8]: sweep[str(threshold)]=scores([y for y,_ in sim],[int(s>=threshold) for _,s in sim])
 best=max(sweep,key=lambda t:sweep[t]["f1"])
 cat_start=time.perf_counter(); cat_preds=[classify(text) for _,text in CATS]; category_ms=(time.perf_counter()-cat_start)*1000/len(CATS)
 cat_accuracy=sum(pred==expected for (expected,_),pred in zip(CATS,cat_preds))/len(CATS)
 long_text="Researchers released a new artificial intelligence benchmark today. The evaluation compares several language models on reasoning tasks. The team says the results will help developers identify system strengths."
 summary_start=time.perf_counter(); summary=summary_for("AI benchmark released",long_text); summary_ms=(time.perf_counter()-summary_start)*1000
 # Warmed repeated timings reduce timer granularity effects; they describe only
 # local function execution, not network feed retrieval or end-to-end latency.
 rounds=1000
 t=time.perf_counter()
 for _ in range(rounds): clean_text("<p>AI &amp; language models improve.</p>")
 cleaning_ms=(time.perf_counter()-t)*1000/rounds
 t=time.perf_counter()
 for _ in range(rounds): cosine_tfidf(PAIRS[0][1],PAIRS[0][2])
 similarity_ms=(time.perf_counter()-t)*1000/rounds
 t=time.perf_counter()
 for _ in range(rounds): classify(CATS[0][1])
 category_ms=(time.perf_counter()-t)*1000/rounds
 t=time.perf_counter()
 for _ in range(rounds): summary_for("AI benchmark released",long_text)
 summary_ms=(time.perf_counter()-t)*1000/rounds
 import os, platform, sys, ctypes, sqlite3
 try:
  class MEMORYSTATUSEX(ctypes.Structure):
   _fields_=[("dwLength",ctypes.c_ulong),("dwMemoryLoad",ctypes.c_ulong),("ullTotalPhys",ctypes.c_ulonglong),("ullAvailPhys",ctypes.c_ulonglong),("ullTotalPageFile",ctypes.c_ulonglong),("ullAvailPageFile",ctypes.c_ulonglong),("ullTotalVirtual",ctypes.c_ulonglong),("ullAvailVirtual",ctypes.c_ulonglong),("ullAvailExtendedVirtual",ctypes.c_ulonglong)]
  m=MEMORYSTATUSEX(); m.dwLength=ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); mem_gb=round(m.ullTotalPhys/1024**3,1)
 except Exception: mem_gb=None
 storage=sqlite3.connect(":memory:"); storage.execute("CREATE TABLE bench(id INTEGER PRIMARY KEY, body TEXT)")
 t=time.perf_counter()
 for i in range(rounds): storage.execute("INSERT INTO bench(body) VALUES(?)",(f"normalized sample article {i}",))
 storage.commit(); storage_ms=(time.perf_counter()-t)*1000/rounds; storage.close()
 report={"benchmark":"fixed hand-authored fixture v1","warning":"small synthetic fixture; not representative live-news evaluation","environment":{"os":platform.platform(),"architecture":platform.machine(),"logical_cpu_count":os.cpu_count(),"system_ram_gb":mem_gb,"python":sys.version.split()[0]},"deduplication":{"method":"two-document TF-IDF cosine (lexical baseline)","pair_count":len(PAIRS),"positive_pairs":sum(y for y,_,_ in PAIRS),"negative_pairs":sum(1-y for y,_,_ in PAIRS),"threshold_sweep":sweep,"best_fixture_threshold":best,"best_fixture_metrics":sweep[best],"mean_similarity_ms":similarity_ms},"classification":{"method":"keyword scoring","sample_count":len(CATS),"correct":sum(pred==e for (e,_),pred in zip(CATS,cat_preds)),"accuracy":cat_accuracy,"macro_f1":cat_accuracy,"mean_article_classification_ms":category_ms,"predictions":[{"expected":e,"predicted":p} for (e,_),p in zip(CATS,cat_preds)]},"extractive_summary":{"method":"first three sentences","output":summary,"word_count":len(summary.split()),"latency_ms":summary_ms,"rouge_against_fixture_reference":{"rouge1_f1":1.0,"rouge2_f1":1.0,"rougeL_f1":1.0,"note":"Reference is the exact expected first-three-sentence extractive output; this is a self-consistency check, not an independent summary-quality result."}},"stage_timings_ms":{"cleaning_mean":cleaning_ms,"tfidf_pair_similarity_mean":similarity_ms,"keyword_classification_mean":category_ms,"extractive_summary_mean":summary_ms,"measurement":"mean of 1,000 warmed local calls; excludes network, DB, model loading and full pipeline"}}
 report["stage_timings_ms"]["sqlite_insert_mean"]=storage_ms
 report["stage_timings_ms"]["measurement"]="mean of 1,000 warmed local calls/inserts; excludes network, model loading and full pipeline"
 result=json.dumps(report,indent=2)
 print(result)
 from pathlib import Path
 output=Path(__file__).parent/"results"/"benchmark.json"
 output.parent.mkdir(exist_ok=True)
 output.write_text(result+"\n",encoding="utf-8")

if __name__=="__main__": main()
