# Learn to rebuild MedTrace, one working feature at a time

Keep the runnable project as a reference. Create a second empty folder if you want to type your own version. Work through these exercises in order and commit one working change at a time. Java developers can map Python lists and dictionaries to familiar list and map operations.

## Lesson 1 · The first extractor

Start with a single line. Create a file called lesson.py in your practice folder.

```python
import re

line = "Example Alpha 10 mg once daily 5 days"
match = re.search(r"\b\d+\s*mg\b", line, re.I)
if match:
    print("Name", line[:match.start()].strip())
    print("Strength", match.group())
else:
    print("Review this line")
```

Run `python lesson.py`. The name is Example Alpha and the strength is 10 mg. In Java, slicing to the start of the match resembles substring(0, start). Try deleting the strength. The key habit is to preserve missing information.

Now open `features.py`. Compare its STRENGTH expression with this small one. Read `medication()` in extraction.py to see how it uses the first matching position.

**First contribution to the real project** — support another literal test label, “Lab report”. Create a failing check in tests/test_workspace.py inside the Workspace class.

```python
    def test_lab_report(self):
        d = parse_pages(["Lab report: Fictional marker"])
        self.assertEqual(d["tests"], "Fictional marker")
```

Run the tests. Inside the TEST expression in features.py add `lab report` as an alternative before `lab(?:s| tests?)?`. Run the tests again and restart the app. Try the new label in New scan → Paste document text. This small exercise teaches a full test, fix and verification cycle.

## Lesson 2 · Build a tiny REST API

In a practice folder with FastAPI and Uvicorn installed, start with an isolated endpoint.

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class RequestText(BaseModel):
    text: str

@app.post("/lines")
def lines(body: RequestText):
    return {"lines": body.text.splitlines()}
```

Save as practice.py and run `python -m uvicorn practice:app --port 8090`. Open http://127.0.0.1:8090/docs and try POST /lines using fictional text. In the full project, trace the matching route from web/app.js through app.py → analyze → parse_pages. The full project turns off the public documentation endpoint.

## Lesson 3 · Connect the interface

Open web/index.html, search for “meds” and then find renderRows in web/app.js. Each row in doc.rows becomes input controls. Watch how oninput clears reviewed. Draw the transition from extracted to edited to reviewed to saved. Try showing how many entries still have missing fields next to the progress count.

## Lesson 4 · Understand the model

1. Read the examples function in train.py. It generates 720 labelled fictional training rows and a separate 192-row template check. Similar templates make this check easy.
2. Print `vector("Example Alpha 10 mg once daily 5 days")` in a Python shell after importing vector from features. The dictionary is similar to a Java HashMap.
3. DictVectorizer assigns each feature a column. LogisticRegression learns one weight per feature per class. The serving code adds weights and a bias, then picks the largest score. Softmax turns scores into relative model probabilities. They are uncalibrated.
4. Open evaluate.py. This separate 18-line challenge set tests field extraction too. Record mistakes. The wording “with breakfast” is timing context. It does not specify a frequency. A useful next feature is a separate timing field that retains the literal phrase.
5. Create new samples and labels before tuning more rules. Keep a private, unseen set so you can measure generalization. Never describe the included results as real prescription accuracy.

## Lesson 5 · Improve the system

| Milestone | Build | Evidence of completion |
| --- | --- | --- |
| Better OCR | Compare local OCR against another handwriting recognizer on licensed, fictional examples. | Character and word error rates by image quality, with failure cases. |
| Field-level NLP | Extend the token model with manually labelled fictional examples and compare it with the rules. | Exact-match scores per field and an abstention rate. |
| Evidence retrieval | Expand the line search to a curated library of vetted documents with per-document access checks. | Retrieval recall on an unseen question set and an explicit no-evidence response. |
| Source-grounded answers | Add a local model only after retrieval works. Require citations and human review. | Verify citation correctness separately from answer quality. |
| Workflow automation | Add explicit workflow states, retry limits and duplicate protection. | Replaying an event twice has the same effect as processing it once. |
| Operations | Add versioned experiments, time measurements and a reproducible release process. | Tagged builds, passing CI checks and a rollback rehearsal. |

For interviews, be ready to explain why a PDF may disagree with its text layer, why an accurate line classifier can still produce a wrong dose, and why the app asks for review before saving. Describe the features you personally implemented and measured.
