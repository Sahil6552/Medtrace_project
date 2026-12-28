# <img src="web/mark.svg" width="32" height="32" alt=""> MedTrace

**Local prescription and lab report review** · Python · FastAPI · scikit-learn · Tesseract OCR · JavaScript · SQLite

MedTrace turns printed English documents into editable records. You can trace each extracted row back to its source, correct mistakes, and compare lab results across two reports. All processing runs on your computer.

[Quick start](#quick-start) · [Try the demo](#try-the-demo) · [How it works](#how-it-works) · [Model results](#model-results) · [Run the tests](#run-the-tests)

> [!IMPORTANT]
> Use fictional records only. MedTrace is an educational prototype. It can miss entries and misread numbers. It has no clinical validation, and its local database is unencrypted.

## What happens when a field is unclear?

Compare the two rows extracted from the [fictional prescription](examples/review.txt).

| Source | Medicine | Strength | Frequency | Duration |
| --- | --- | --- | --- | --- |
| Page 1, line 5 | Example Alpha | 10 mg | Once daily | 5 days |
| Page 1, line 6 | Example Beta | *Left blank* | Twice daily | 7 days |

Line 6 says `unclear` where the strength should be. MedTrace leaves the field empty and flags the row for review. **Model output** shows why the two extraction methods disagree. You can inspect the source and leave the value blank. Editing a reviewed row clears its checkbox.

## Quick start

The project was tested with **Python 3.12**. Clone the repository or extract the complete ZIP, then open the folder containing `app.py`. The first launch downloads Python packages. The bundled examples work without an API key, GPU, account, or OCR installation.

**Windows** — Double-click [start_windows.bat](start_windows.bat) or run it from PowerShell.

```powershell
.\start_windows.bat
```

**macOS or Linux** — Install Python with `venv` support, then run the launcher.

```sh
sh start.sh
```

Keep the terminal open. The launcher first tries [127.0.0.1:8001](http://127.0.0.1:8001) and selects another free port if needed. Use the address printed in the terminal. Press **Ctrl+C** to stop the server.

<details>
<summary>Windows troubleshooting and manual setup</summary>

If the launcher cannot install dependencies, try a separate Python 3.12 environment from the project folder.

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe app.py
```

If VS Code reports a missing FastAPI module, use **Python: Select Interpreter** and select the environment you installed. The launcher uses `.venv\Scripts\python.exe`. The manual commands above use `.venv312\Scripts\python.exe`.

</details>

<details>
<summary>Docker Compose</summary>

```sh
docker compose up --build
```

The [container](Dockerfile) includes Tesseract. [Compose](compose.yaml) uses the fixed host port 8001 and a separate named volume. Free that port or change the host mapping before starting. Run `docker compose down` to stop the service and keep its volume.

</details>

## Try the demo

| Try this | What to look for |
| --- | --- |
| **Overview → Try sample** | Open the [sample PDF](examples/sample.pdf). In **Ask this scan**, enter “What is the frequency for Beta?” Select the quote to jump to page 1, line 8. |
| **Overview → Unclear prescription** | Check the missing strength and compare the rule output with the token model. Mark each entry **Reviewed** to enable **Save to history**. |
| **Lab report** and **Follow-up report** | Review and save both examples. Under **History → Compare two**, select the earlier report on the left. Demo Amber changes from 8.4 to 7.9 AU/L, a difference of −0.5 AU/L. |
| **History → View details** | Export JSON, print a summary, or choose a review reminder. Import the calendar file to get an alert while the app is closed. |

For a custom upload, try the same fictional record as a [selectable PDF](examples/MedTrace_Test.pdf) or a [PNG image](examples/MedTrace_Test.png). Images and scanned PDF pages require **Tesseract with English language data**. The app checks the system PATH and `C:\Program Files\Tesseract-OCR\tesseract.exe` on Windows. Restart MedTrace after installation and check the OCR status on **Overview**.

## How it works

```mermaid
flowchart TD
  A["PDF, image or pasted text"] --> B{"Readable text available?"}
  B -->|Yes| C["Keep page and line references"]
  B -->|No| D["Run Tesseract OCR"]
  D --> C
  C --> E["Classify lines and extract medicine fields"]
  C --> F["Read lab values and printed intervals"]
  E --> G["Check fields against token predictions"]
  G --> H["Review and correct the draft"]
  F --> H
  H -->|All rows reviewed| I["Save reviewed fields in SQLite"]
```

- **Document processing.** [PDFium and Pillow](documents.py) provide page previews and image preprocessing. OCR word scores help flag lines that need closer review.
- **Medicine extraction.** A [line classifier and extraction rules](extraction.py) identify candidates and copy literal fields. A separate [token classifier](tagger.py) labels individual words. Both classifiers use logistic regression trained with scikit-learn. The app reads their JSON weights at runtime.
- **Lab comparison.** The [lab parser](lab.py) reads numeric results and two printed limits. Comparisons require matching test names and identical units. Duplicate names suppress the numeric difference.
- **Source search.** The [JavaScript search module](web/retrieval.js) ranks matching lines with BM25 and returns verbatim quotes. Searches use the original text even after form edits. Hindi topic buttons provide a few preset queries.
- **Storage.** [FastAPI](app.py) validates the submitted fields and review flags. SQLite stores reviewed records, local profiles, sessions, and reminders.

## Model results

The [bundled benchmark](web/benchmark.json) measures **synthetic English text**. Training and evaluation use similar layouts. These scores exclude OCR and cannot establish performance on real prescriptions.

| Task | Training data | Evaluation data | Result |
| --- | ---: | ---: | ---: |
| Line classification | 720 lines | 192 lines | 1.0000 macro F1 |
| Token classification | 600 lines | 1,128 tokens across 120 lines | 0.9647 macro F1 |
| Every token correct on a line | Same token model | 120 lines | 87 of 120 (72.5%) |

The token score gives each label equal weight. The stricter whole-line check counts a line as correct only when every token matches. **33 of the 120 lines had at least one incorrect label.** This is why the review screen shows source evidence alongside predictions.

A separate [18-line development exercise](evaluate.py) includes 12 medicine entries. The parser matched 11 of 12 expected frequency fields. The remaining label was “with breakfast”. The parser left the frequency blank. The phrase describes timing without specifying how often.

## Run the tests

Activate your project’s virtual environment first. For the default Windows launcher, run `.\.venv\Scripts\Activate.ps1` in PowerShell. On macOS or Linux, run `. .venv/bin/activate`. Use Node.js 22 or newer for the JavaScript checks.

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node tests/search.test.js
node tests/numbers.test.js
python benchmark.py --check
```

The [GitHub Actions workflow](.github/workflows/checks.yml) defines checks for Windows and Linux. The Linux job also installs Tesseract and runs a Chromium walkthrough.

<details>
<summary>Run the browser walkthrough locally</summary>

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser_flow.py
```

</details>

<details>
<summary>Retrain both models and regenerate the benchmark</summary>

The generators use fictional data and fixed seeds. These commands overwrite the bundled model files and report. Review the changes and restart the app.

```sh
python train.py
python train_tokens.py
python benchmark.py
```

</details>

## Privacy and limits

- **Local history.** A fresh installation uses `~/.medtrace/workspace.db`. On Windows, paste `%USERPROFILE%\.medtrace` into File Explorer. History excludes original images, filenames, raw text, and model predictions. Keep the database, exported records, and private documents out of Git.
- **Profiles.** Sign in before saving to keep a separate profile history. Sessions expire after 12 hours. Guest access depends on a 30-day browser cookie. Clearing that cookie removes access while leaving the rows on disk. Use **History → Delete** to remove a record.
- **Inputs.** Use trusted printed English documents with one entry per line. Files can be up to 8 MiB, PDFs up to four pages, and images up to 16 megapixels with an 8,000-pixel maximum per side. Pasted text can contain up to 24,000 characters across 500 non-empty lines, with 500 characters per line.
- **Extraction.** Each record supports 24 medicines and 40 lab results. Handwriting and complex tables can produce incomplete results. Lab rows need a name, numeric value, unit, and both printed limits on one line. Ambiguous dates remain blank.

<details>
<summary>Configuration and upgrades from earlier versions</summary>

| Native setting | Purpose |
| --- | --- |
| `MEDTRACE_PORT` | Preferred port, initially 8001 |
| `MEDTRACE_OPEN=0` | Disable automatic browser launch |
| `MEDTRACE_DB` | Choose a database path outside the repository |

Without an explicit override, MedTrace looks for an existing `workspace.db` in `~/.medtrace`, `~/.rxlens`, then `~/.scanplus-pro`. It opens the first match in place and preserves its cookie names. Use the same browser and hostname for guest history. Previous database overrides are recognized. The app never merges databases. Starter and Docker workspaces stay separate.

</details>

## Further reading

[Engineering notes](docs/ENGINEERING.md) · [Three-minute walkthrough](docs/DEMO.md) · [Rebuild exercises](docs/BUILD_FROM_SCRATCH.md) · [Inter font license](web/fonts/OFL.txt)
