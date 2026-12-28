"""Evaluate the bundled weights on synthetic data and write the in-app model report."""
import argparse
import hashlib
import json
from pathlib import Path
from sklearn.metrics import f1_score, classification_report
from extraction import classify
from train import examples
from train_tokens import evaluate as evaluate_tagger
from evaluate import run

ROOT = Path(__file__).parent
OUTPUT = ROOT / "web" / "benchmark.json"


def report():
    holdout = list(examples(True))
    y = [label for label, _ in holdout]
    pred = [classify(text)[0] for _, text in holdout]
    scores = classification_report(y,pred,zero_division=0,output_dict=True)
    result = {
        "scope": "Synthetic English templates and a development set. No OCR or clinical validation.",
        "models": {},
        "line_classifier": {
            "lines":len(y),"macro_f1":round(f1_score(y,pred,average="macro"),4),
            "by_class":{label:round(scores[label]["f1-score"],4) for label in sorted(set(y))}
        },
        "field_tagger": evaluate_tagger(),
        "development_set":run()
    }
    for name in ["tokens","lines"]:
        payload=(ROOT/"models"/(name+".json")).read_bytes()
        result["models"][name]={"sha256":hashlib.sha256(payload).hexdigest(),
                                "train_size":json.loads(payload)["training_lines" if name=="tokens" else "training_rows"]}
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true",help="Check the saved report matches the current models")
    args=parser.parse_args()
    data=report()
    print(json.dumps(data,indent=2))
    if args.check:
        if json.loads(OUTPUT.read_text(encoding="utf-8"))!=data:
            raise SystemExit("Model report changed. Run python benchmark.py and review the differences.")
    else:
        OUTPUT.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
