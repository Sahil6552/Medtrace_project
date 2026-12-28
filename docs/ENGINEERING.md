# How MedTrace works

## From a file to a reviewed record

1. The browser sends a multipart file or pasted text to FastAPI. The API limits size, rejects unknown hosts and uses same-origin browser requests with a custom header.
2. documents.py renders previews with PDFium and reads each page's existing text layer first. Pages without one use Tesseract. PNG and JPEG inputs go through orientation correction, grayscale conversion and contrast adjustment for OCR. Tesseract returns word boxes and scores. The lowest word score on each line is shown as a review aid. The cutoff of 70 is a heuristic.
3. extraction.py preserves page and line numbers. A logistic regression classifier scores medicine, test, date and other lines. A numeric table pattern handles supported lab rows. Medicine candidates also require structural evidence. Explicit date and test labels get separate handling.
4. Regular expressions copy literal fragments into an editable form. Multiple matching amounts, ranges and unclear notation can trigger warnings. Missing details stay blank. Duplicated medicine or lab names are flagged for comparison.
5. A second multiclass logistic regression classifier in tagger.py labels words from surrounding tokens, word case and position. It groups adjacent words with the same predicted tag to make spans. A disagreement warning compares those spans with the initial rule output. The model never replaces a field automatically.
6. The browser keeps a draft. Source links use the line index in that draft. The model inspector compares current values with the original predictions, while disagreement flags refer to the original extraction. Editing a field clears that row's review. Editing date or test metadata clears all reviews.
7. FastAPI validates the submitted shape, value lengths, numeric intervals and strict boolean review flags. Saving requires at least one reviewed row. SQLite stores only the reviewed fields and record metadata. Human review is a workflow gate. Checking a box cannot establish the truth of a value.

## Why two classifiers?

The line model answers “what type of line is this?” while the word model asks “which field does this word belong to?” A correct line label can still contain a misidentified name or a missing frequency. The model uses generated names and templates. Similar layouts occur in both training and evaluation. It cannot establish real-world performance.

The app uses scikit-learn during training. The weights, feature names and intercepts are exported to JSON. The server scores those features in Python, keeping the interactive installation small. Both generators have fixed random seeds. The training scripts use synthetic data exclusively and do not read saved scans.

## Measuring quality

Run python benchmark.py --check to reproduce the report against the packaged weights. The report contains model fingerprints, per-class F1 values, line and token macro F1, the count of perfectly labelled lines and the errors from a separate 18-line development exercise. Use python evaluate.py to inspect the small exercise without scikit-learn. None of these measures OCR quality. The PNG tests check a few known words and do not measure overall character error.

## Evidence search

web/retrieval.js checks direct matches and maps a small vocabulary to source types. It requires all remaining topic words and ranks matches using BM25. The question panel presents at most 12 verbatim lines per search. It links results to the current document and returns a no-match message when evidence is missing. This is extractive retrieval. There is no generated answer or cross-record search.

## History, comparisons and reminders

Laboratory results use the bounds entered in the form. The UI compares decimal strings using fixed-point integers at eight decimal places. A numeric difference requires one matching test name per record and identical unit text. No unit conversion or interpretation occurs. The record picker defaults to the two most recently saved records. Select the earlier document on the left to compare chronologically.

Reminders are linked to saved rows and scheduled in UTC after the browser converts the chosen local time. The reminders tab refreshes while open. A calendar export contains a generic title, times and event identifier. There is no background messaging service. A database constraint prevents duplicate reminders for one scan and timestamp.

## Interfaces

| Endpoint | Role |
| --- | --- |
| GET /api/history | Active profile, OCR availability, reviewed records and reminders |
| GET /api/example/{name} | Load sample, review, lab or followup |
| POST /api/scan or /api/text | Extract a draft |
| POST /api/profile/register or /api/profile/login | Create a local profile or start a session |
| POST /api/logout | Revoke the session and return to guest mode |
| POST /api/history | Save reviewed document fields |
| DELETE /api/history/{id} | Remove a record and its local reminders |
| POST /api/reminders | Schedule one review |
| PATCH or DELETE /api/reminders/{id} | Mark complete, reopen or remove |

The browser sends X-MedTrace with the value local. After loading history it also sends a workspace identifier to detect a changed profile during a write. Record access is derived from the cookie and checked by the server. SQLite uses parameterized queries. A profile passphrase uses a per-account random salt and scrypt. The session table holds fingerprints of expiring random tokens. Guest history uses a separate cookie.

## Known limitations

- The PDF text layer can differ from visible content. The parser cannot reconstruct arbitrary multi-column layouts, handwriting, inequality results or multi-line medicine orders.
- Similar templates can inflate benchmark scores. A stronger evaluation would collect independent fictional layouts, split by document source and measure complete row matches, missed rows and errors after OCR.
- Browser cookies on a loopback host can be shared across local ports. The local database and exports contain plaintext. Only use fictional examples on a personal development machine. This demo lacks production access controls, audit history, account recovery and encryption at rest.
- The local launcher reserves a free loopback socket before starting Uvicorn. The optional Docker configuration uses a fixed host mapping instead.
