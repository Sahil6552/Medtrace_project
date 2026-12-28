# A three-minute interview demo

## 0:00 to 0:40 · Start with a problem

Show the printed prescription. Explain how manually copying a document can introduce mistakes. Point to the original and the extracted fields. Click Ask this scan, enter “What is the frequency for Beta?” and open the source quote. Explain why it is important that a reviewer can inspect the original.

## 0:40 to 1:25 · Show a failure

Open the unclear prescription. Click Model output and compare the predictions with the actual source. The second entry has an unclear strength. Show that the draft leaves that field blank. Check one row, then change a field to demonstrate that the Reviewed box resets. Discard the changes when moving on.

## 1:25 to 2:15 · Show the complete workflow

Save the lab report and follow-up report after checking the four rows in each. Open Compare two. Demo Amber changes by -0.5 AU/L. Demo Frost stays at 28%. Explain why comparing duplicate names or values with different units could be misleading. Open a record to see Print / PDF, JSON export and review reminders.

## 2:15 to 3:00 · Explain the evidence

Open Model results. The bundled token classifier was trained on 600 synthetic lines. It achieved 0.9647 token macro F1 on 1,128 tokens across 120 synthetic lines with different names. Every token was correct on 87 of those 120 lines. That is 72.5% completely correct lines. Discuss why individual token performance can look high even when some complete lines have errors.

The separate development exercise contains 18 short examples, including 12 medicine rows. The frequency field matches 11 of 12 expected values. The unmatched phrase “with breakfast” describes timing context. A separate timing field would be a reasonable improvement. Do not present the exercise as real-world accuracy.

## Questions worth rehearsing

**Why use rules and two models?** Rules are easy to inspect. A line classifier can identify likely rows and a word model provides a second reading. The disagreement indicator helps focus review. None of these signals guarantees correctness.

**How is a scanned PDF different from an ordinary PDF?** The scan may have no text layer. The reader renders that page and runs OCR locally. Poor printing or alignment can cause recognition errors before the classifier sees the words.

**How does the question panel work?** It searches the current source lines and ranks evidence using term frequency, document frequency and line length. It returns quotes with page and line references. There is no LLM.

**What would you measure next?** Compare complete-row matches on independently created layouts. Measure OCR character and word error rates separately. Compare model disagreements with reviewer corrections on a labelled test set.

**What is your contribution?** Identify what you implemented, tested or changed personally. Reproduce a failure, add a regression test and explain the actual fix. Describe the project as a local educational prototype. Avoid claims of clinical accuracy, deployment, real users or time saved without supporting data.

## Resume wording to adapt after working through the code

MedTrace | Python, FastAPI, scikit-learn, Tesseract, SQLite, JavaScript

- Implemented a local document review workflow with source-linked text extraction, editable fields, lab comparisons and reviewer confirmation.
- Evaluated a word-level field classifier on 120 synthetic lines and reported both token macro F1 and complete-line agreement.
- Tested document uploads, missing fields, profile isolation and reminder ownership with automated API checks.
