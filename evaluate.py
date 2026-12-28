"""A small independent challenge set for measuring extraction on synthetic English text."""
from extraction import parse_pages
from pathlib import Path
import json

CASES = [
 ("Demo Birch 5 mg once daily 3 days", ("Demo Birch","5 mg","once daily","3 days")),
 ("Medicine: Sample R 8 ml every morning for 1 week", ("Sample R","8 ml","every morning","1 week")),
 ("Example Gold | 1 mcg | nightly | 7 days", ("Example Gold","1 mcg","nightly","7 days")),
 ("Tablet Sample P 5 mg", ("Sample P","5 mg","","")),
 ("Example Lake 2 mg twice a day", ("Example Lake","2 mg","twice a day","")),
 ("Example T 10 mg as needed 2 days", ("Example T","10 mg","as needed","2 days")),
 ("Example Sand 3 mg twice daily for 4 days", ("Example Sand","3 mg","twice daily","4 days")),
 ("Example Z 0.5 mg weekly 2 weeks", ("Example Z","0.5 mg","weekly","2 weeks")),
 ("Sample Sky 5 mg morning and night for 6 days", ("Sample Sky","5 mg","morning and night","6 days")),
 ("Demo Wave 12 mg with breakfast 5 days", ("Demo Wave","12 mg","with breakfast","5 days")),
 ("Example Amber | unclear | twice daily | 7 days", ("Example Amber","","twice daily","7 days")),
 ("Demo Circle 20 mg every other day 14 days", ("Demo Circle","20 mg","every other day","14 days")),
 ("Follow-up in 3 days", None),
 ("Tests: Fictional panel", None),
 ("Patient: Sample User", None),
 ("Call the training clinic", None),
 ("Date: 2026-12-12", None),
 ("Notes: previous strength was 5 mg", None)
]
FIELDS=['name','strength','frequency','duration']

def run():
    tp=fp=fn=0
    totals={k:0 for k in FIELDS}
    errors=[]
    for line,expected in CASES:
        extracted=parse_pages([line])['rows']
        predicted=extracted[0] if extracted else None
        if expected is None:
            if predicted:
                fp+=1
                errors.append({'line':line,'issue':'extra medicine row'})
            continue
        if not predicted:
            fn+=1
            errors.append({'line':line,'issue':'missed medicine row'})
            continue
        tp+=1
        for k,value in zip(FIELDS,expected):
            if predicted[k].casefold()==value.casefold():
                totals[k]+=1
            else:
                errors.append({'line':line,'field':k,'expected':value,'got':predicted[k]})
    return {'set':'Fictional text lines only. No OCR or clinical testing.','lines':len(CASES),
           'medicine_detection':{'true_positive':tp,'false_positive':fp,'false_negative':fn,
           'f1':round(2*tp/(2*tp+fp+fn),3)},'correct_fields':totals,
           'expected_medicine_rows':tp+fn,'errors':errors}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))
