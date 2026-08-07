#!/usr/bin/env python3
"""
AEGIS Telemetry Anomaly Detection - Full Evaluation Pipeline Runner
====================================================================
Runs the complete evaluation pipeline then prints a professional
comparison table to the terminal.

No existing evaluation logic is modified. All computation lives in:
  ml/evaluation/evaluation.py
  ml/evaluation/model_comparison.py

Usage:
    venv/bin/python run_evaluation_pipeline.py
"""

import sys, json, time, re
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

# ── ANSI helpers ─────────────────────────────────────────────────────────────
def _c(code, t): return f"\033[{code}m{t}\033[0m"
def BOLD(t):     return _c("1",  t)
def DIM(t):      return _c("2",  t)
def CYAN(t):     return _c("96", t)
def GREEN(t):    return _c("92", t)
def YELLOW(t):   return _c("93", t)
def RED(t):      return _c("91", t)
def MAGENTA(t):  return _c("95", t)
def WHITE(t):    return _c("97", t)
def BLUE(t):     return _c("94", t)

THICK = "═"; THIN = "─"
def hline(c=THIN, w=132): return c * w
def strip(s):  return re.sub(r'\033\[[0-9;]*m', '', s)

def banner(title, w=132):
    pad = (w - len(title) - 2) // 2
    top = "╔" + THICK*(w-2) + "╗"
    mid = "║" + " "*pad + BOLD(WHITE(title)) + " "*(w-2-pad-len(title)) + "║"
    bot = "╚" + THICK*(w-2) + "╝"
    return f"\n{top}\n{mid}\n{bot}\n"

def section(title):
    return f"\n{BOLD(CYAN('▶  '+title))}\n{DIM(hline())}"

def medal(rank):
    return {1:"🥇 #1", 2:"🥈 #2", 3:"🥉 #3"}.get(rank, f"   #{rank}")

# ── Formatters ────────────────────────────────────────────────────────────────
def pct(v, best=None):
    if v is None: return DIM("  N/A  ")
    s = f"{v*100:6.2f}%"
    return GREEN(BOLD(s)) if (best is not None and abs(v-best)<1e-9) else s

def ftime(v):
    if v is None or v == 0: return DIM("    —    ")
    if v < 0.001: return f"{v*1000:.3f}ms"
    if v < 60:    return f"{v:.4f} s"
    return f"{v/60:.2f}min"

def ftput(v):
    if v is None: return DIM("   N/A   ")
    if v >= 1e6:  return f"{v/1e6:.2f}M/s"
    if v >= 1e3:  return f"{v/1e3:.1f}K/s"
    return f"{v:.1f}/s"

# ── Table renderer ────────────────────────────────────────────────────────────
COLS = [7, 17, 7, 9, 10, 9, 9, 9, 11, 11, 11, 10]
HDRS = ["Rank","Model","Dataset","Accuracy","Precision","Recall",
        "F1-Score","ROC-AUC","Train Time","Infer Time","Throughput","Composite"]

def _cell(text, width, align="center"):
    vis = strip(text)
    pad = max(0, width - len(vis))
    if align == "left":  return text + " "*pad
    if align == "right": return " "*pad + text
    lp = pad//2; rp = pad-lp
    return " "*lp + text + " "*rp

def trow(cells, sep="║"):
    parts = [f" {_cell(c, w, 'left' if i==1 else 'center')} "
             for i,(c,w) in enumerate(zip(cells, COLS))]
    return sep + sep.join(parts) + sep

def tsep(c=THIN, x="+"):
    return x + x.join(c*(w+2) for w in COLS) + x

# ── Main ──────────────────────────────────────────────────────────────────────
def run():
    print(banner("AEGIS  ·  AI-Driven Telemetry Anomaly Detection  ·  Full Evaluation Pipeline"))
    print(BOLD(CYAN("  Running the complete AEGIS evaluation pipeline …\n")))
    t0 = time.perf_counter()

    # Step 1 – execute pipeline
    print(DIM("  [1/3]  Calling run_full_comparison_pipeline() …\n"))
    try:
        from ml.evaluation.model_comparison import run_full_comparison_pipeline
        run_full_comparison_pipeline()
        print(f"\n  {GREEN('✔')}  Pipeline execution complete.\n")
    except Exception as exc:
        print(RED(f"\n  ✘  Pipeline error: {exc}"))
        print(YELLOW("  ℹ  Attempting to display existing cached report …\n"))

    # Step 2 – load results
    reports_dir  = _BASE_DIR / "reports" / "generated"
    summary_json = reports_dir / "model_comparison_summary.json"
    if not summary_json.exists():
        print(RED(f"  ✘  {summary_json} not found."))
        sys.exit(1)

    print(DIM(f"  [2/3]  Loading results from {summary_json.name} …\n"))
    with open(summary_json) as fh:
        summary = json.load(fh)

    ranked       = summary["rankings"]
    n_models     = summary["total_models_evaluated"]
    gen_at       = summary.get("generated_at", "N/A")

    print(f"  {GREEN('✔')}  Loaded {BOLD(str(n_models))} model results  |  "
          f"Report generated: {DIM(gen_at)}\n")
    print(DIM("  [3/3]  Rendering comparison table …\n"))

    # Step 3 – find best values for column highlighting
    def bv(key, mn=False):
        vs = [r[key] for r in ranked if r.get(key) is not None]
        return (min(vs) if mn else max(vs)) if vs else None

    b_acc  = bv("accuracy")
    b_prec = bv("precision")
    b_rec  = bv("recall")
    b_f1   = bv("f1_score")
    b_roc  = bv("roc_auc")
    b_comp = bv("composite_score")
    b_tp   = bv("throughput_samples_per_sec")
    b_inf  = bv("inference_time_sec", mn=True)

    MODEL_CLR = {"RandomForest": CYAN, "XGBoost": YELLOW, "IsolationForest": MAGENTA}

    # ── comparison table ──────────────────────────────────────────────────
    print(section("Complete Model Evaluation Results — All Models × All Datasets"))
    print()
    print(tsep(THICK, "╔"))
    print(trow([BOLD(WHITE(h)) for h in HDRS], "║"))
    print(tsep(THICK, "╠"))

    for idx, it in enumerate(ranked):
        rank  = it.get("rank", "?")
        mname = it.get("model", "Unknown")
        ds    = it.get("mission", "?")
        acc   = it.get("accuracy")
        prec  = it.get("precision")
        rec   = it.get("recall")
        f1    = it.get("f1_score")
        roc   = it.get("roc_auc")
        trt   = it.get("training_time_sec", 0)
        inf   = it.get("inference_time_sec")
        tp    = it.get("throughput_samples_per_sec")
        comp  = it.get("composite_score")

        mn_s  = MODEL_CLR.get(mname, WHITE)(BOLD(mname))
        ds_s  = GREEN(ds) if ds == "SMAP" else CYAN(ds)

        inf_s = GREEN(BOLD(ftime(inf))) if (inf and b_inf and abs(inf-b_inf)<1e-9) else ftime(inf)
        trt_s = GREEN(BOLD(ftime(trt))) if (trt and trt > 0) else DIM("    —    ")
        tp_s  = GREEN(BOLD(ftput(tp)))  if (tp  and b_tp  and abs(tp -b_tp )<1e-3) else ftput(tp)

        if comp is not None and b_comp is not None and abs(comp-b_comp) < 1e-9:
            comp_s = GREEN(BOLD(f"{comp:.4f}"))
        else:
            comp_s = f"{comp:.4f}" if comp is not None else DIM("  N/A  ")

        cells = [
            medal(rank), mn_s, ds_s,
            pct(acc, b_acc), pct(prec, b_prec), pct(rec, b_rec),
            pct(f1,  b_f1),  pct(roc, b_roc),
            trt_s, inf_s, tp_s, comp_s,
        ]
        print(trow(cells, "║"))
        if idx < n_models - 1:
            print(tsep("─", "╟"))

    print(tsep(THICK, "╚"))

    # ── best model summary ────────────────────────────────────────────────
    best = ranked[0]
    saved_dir = _BASE_DIR / "saved_models"

    print(section("Best Selected Model Summary"))
    print()

    comp_val   = best['composite_score']
    f1_val     = best['f1_score']
    roc_val    = best.get('roc_auc')
    prec_val   = best['precision']
    rec_val    = best['recall']
    acc_val    = best['accuracy']
    trt_val    = best.get('training_time_sec', 0)
    inf_val    = best.get('inference_time_sec')
    tp_val     = best.get('throughput_samples_per_sec')

    roc_str  = f"{roc_val:.6f}" if roc_val else DIM("N/A")

    print(f"  {GREEN('★')} {BOLD('Model Name       :')}  {GREEN(BOLD(best['model']))}")
    print(f"  {GREEN('★')} {BOLD('Dataset          :')}  {CYAN(best['mission'])}")
    print(f"  {GREEN('★')} {BOLD('Composite Score  :')}  {GREEN(BOLD(str(round(comp_val, 6))))}")
    print(f"  {GREEN('★')} {BOLD('F1-Score         :')}  {GREEN(BOLD(str(round(f1_val, 6))))}")
    print(f"  {GREEN('★')} {BOLD('ROC-AUC          :')}  {roc_str}")
    print(f"  {GREEN('★')} {BOLD('Precision        :')}  {round(prec_val, 6)}")
    print(f"  {GREEN('★')} {BOLD('Recall           :')}  {round(rec_val, 6)}")
    print(f"  {GREEN('★')} {BOLD('Accuracy         :')}  {round(acc_val, 6)}")
    print(f"  {GREEN('★')} {BOLD('Training Time    :')}  {ftime(trt_val)}")
    print(f"  {GREEN('★')} {BOLD('Inference Time   :')}  {ftime(inf_val)}")
    print(f"  {GREEN('★')} {BOLD('Throughput       :')}  {ftput(tp_val)}")

    # ── output artifact locations ──────────────────────────────────────────
    print(section("Output Artifact Locations"))
    print()
    fig_dir = reports_dir / "figures"
    locs = [
        ("Best Model (.pkl)          ", saved_dir / "best_model.pkl"),
        ("Best Model Metadata (.json)", saved_dir / "best_model_metadata.json"),
        ("Comparison Report (.md)    ", reports_dir / "model_comparison_report.md"),
        ("Comparison Summary (.json) ", reports_dir / "model_comparison_summary.json"),
        ("Individual Eval Reports    ", reports_dir),
        ("Figures & Graphs           ", fig_dir),
    ]
    for label, path in locs:
        tick = GREEN("✔") if path.exists() else RED("✘")
        print(f"  {tick}  {BOLD(label)}  {DIM(str(path))}")

    if fig_dir.exists():
        figs = sorted(fig_dir.glob("*.png"))
        if figs:
            print()
            print(f"  {DIM('Generated figures:')}")
            for f in figs:
                print(f"    {DIM('·')}  {f.name}")

    # ── pipeline statistics ────────────────────────────────────────────────
    elapsed = time.perf_counter() - t0
    print(section("Pipeline Statistics"))
    print()
    print(f"  {BOLD('Total Models Evaluated   :')}  {BOLD(CYAN(str(n_models)))}")
    print(f"  {BOLD('Datasets Covered         :')}  MSL, SMAP")
    print(f"  {BOLD('Best Model Selected      :')}  {GREEN(BOLD(best['model']))} on {CYAN(best['mission'])}")
    best_comp_str = str(round(comp_val, 4))
    print(f"  {BOLD('Best Composite Score     :')}  {GREEN(BOLD(best_comp_str))}")
    print(f"  {BOLD('Pipeline Wall-Clock Time :')}  {ftime(elapsed)}")

    # ── final ranking bar chart ────────────────────────────────────────────
    print(section("Final Model Rankings — Composite Score Visualisation"))
    print()
    for it in ranked:
        bar_n = int(it["composite_score"] * 50)
        bar   = GREEN("█" * bar_n) + DIM("░" * (50 - bar_n))
        label = f"{it['model']:<18}  [{it['mission']}]"
        score = str(round(it["composite_score"], 4))
        print(f"  {medal(it['rank'])}  {BOLD(label)}  {bar}  {BOLD(score)}")

    # ── footer ─────────────────────────────────────────────────────────────
    foot = (
        "  ✔  AEGIS Evaluation Pipeline Complete  ·  "
        f"Best Model: {best['model']} ({best['mission']})  ·  "
        f"Composite: {round(comp_val,4)}  ·  "
        f"Wall Time: {round(elapsed,2)}s"
    )
    print()
    print(hline(THICK, 132))
    print(BOLD(GREEN(foot)))
    print(hline(THICK, 132))
    print()

if __name__ == "__main__":
    run()
