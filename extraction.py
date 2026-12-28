"""A local, two-stage extractor. Preserve the source and never fill a missing value."""
import json, math, re
from datetime import date
from pathlib import Path
from lab import read_lab
from tagger import spans
from features import vector, STRENGTH, FREQUENCY, DURATION, DATE, TEST, MED

MODEL=json.loads((Path(__file__).parent/'models/lines.json').read_text(encoding='utf-8'))

def classify(line):
    scores=MODEL['bias'].copy()
    for key,x in vector(line).items():
        for j,w in enumerate(MODEL['weights'].get(key, ())):
            scores[j]+=x*w
    best=max(range(len(scores)), key=scores.__getitem__)
    probability=1/sum(math.exp(s-scores[best]) for s in scores)
    return MODEL['labels'][best],probability

def medication(line):
    """Capture literal fragments only. Never turn marks on an image into a dose."""
    line=re.sub(r'^\s*(?:\d{1,2}[.)]|[-•*])\s*','',line)
    line=MED.sub('',line)
    fields={'name':'','strength':'','frequency':'','duration':''}
    start=len(line)
    warnings=[]
    for name,pattern in [('strength',STRENGTH),('frequency',FREQUENCY),('duration',DURATION)]:
        hits=list(pattern.finditer(line))
        if hits: start=min(start,hits[0].start())
        if len(hits)==1:
            fields[name]=hits[0].group()
        elif len(hits)>1:
            warnings.append('Multiple '+name+' values')
    name=re.split(r'\s*(?:\||;|\t|\s{2,})\s*',line[:start])[0]
    name=re.sub(r'\s+for$','',name,flags=re.I).strip(' ,:-|')
    if name and re.search('[a-zA-Z]',name): fields['name']=name
    if re.search(r'\b\d+-\d+-\d+\b|\?|\b(unclear|unknown|illegible)\b',line,re.I):
        warnings.append('Ambiguous source notation')
    if re.search(r'\d\s*(?:mg|mcg|g)\s*/|\d\s*[-–]\s*\d+\s*(?:mg|ml|days?|weeks?)\b',line,re.I):
        fields['strength']=''
        fields['duration']=''
        warnings.append('Complex amount or range')
    return fields,warnings

def normalized_date(text):
    """Accept year-first and unambiguous day-first dates. Never guess day/month order."""
    a,b,c = re.split(r"[-./]", text)
    if len(a)==4:
        y,m,d = int(a),int(b),int(c)
    elif int(a)>12 or int(a)==int(b):
        y,m,d = int(c),int(b),int(a)
    else:
        return ""
    try:
        return date(y,m,d).isoformat()
    except ValueError:
        return ""


def parse_pages(pages, quality=None):
    rows, labs, lines, tests, dates, alerts = [], [], [], [], [], []
    for page,content in enumerate(pages,1):
        for i,raw in enumerate(content.splitlines(),1):
            line=raw.strip()[:500]
            if not line:
                continue
            if len(lines)>=500:
                raise ValueError("Limit the document to 500 non-empty lines.")
            ref=len(lines)
            label,score=classify(line)
            flags=[]
            confidence=(quality or {}).get((page,i))
            if confidence is not None and confidence<70:
                flags.append("Low OCR score · verify against image")
            source={"page":page,"line":i,"text":line,"label":"other","ocr":confidence}
            lines.append(source)
            lab=read_lab(line)
            if lab:
                source["label"]="lab"
                lab["flags"].extend(flags)
                labs.append({**lab,"ref":ref})
                continue
            if TEST.match(line):
                t=TEST.sub("",line).strip()
                if t:
                    source["label"]="test"
                    tests.append(t)
                continue
            hits=DATE.findall(line)
            if hits and (label=="date" or re.search(r"\b(date|issued|written)\b",line,re.I)):
                source["label"]="date"
                dates.extend(normalized_date(hit) for hit in hits)
                continue
            # Leave unsupported mixed lines visible in the text pane.
            has_marker = STRENGTH.search(line) or MED.match(line) or (FREQUENCY.search(line) and DURATION.search(line))
            if not has_marker or label!="medicine" or re.match(r"^(?:notes?|patient|allergies|history|follow[- ]?up)\s*[:\-]",line,re.I):
                continue
            source["label"]="medicine"
            fields,warnings=medication(line)
            predictions=spans(line)
            if score < .8:
                warnings.append("Uncertain line type")
            predicted={k:" ".join(s["text"] for s in predictions if s["field"]==k) for k in fields}
            if any(predicted[k].casefold()!=v.casefold() for k,v in fields.items()):
                warnings.append("Model and rules differ")
            rows.append({**fields,"ref":ref,"flags":flags+warnings,"predictions":predictions})
    if len(rows)>24 or len(labs)>40:
        raise ValueError("Limit each document to 24 medicines and 40 lab results.")
    if dates and (len(set(dates))!=1 or not dates[0]):
        alerts.append("Date missing or ambiguous. Check the original date.")
    if any(l["ocr"] is not None and l["ocr"]<70 for l in lines):
        alerts.append("Some words have low OCR scores. Inspect the image for missing rows.")
    if any(l["label"]=="other" and (STRENGTH.search(l["text"]) or (MED.match(l["text"]) and "strength" not in l["text"].lower())) for l in lines):
        alerts.append("Some lines with possible amounts were skipped. Check the Text tab.")
    for items in [rows,labs]:
        names=[r["name"].casefold() for r in items]
        for row in items:
            if names.count(row["name"].casefold())>1:
                row["flags"].append("Repeated name · check for duplicates")
    return {"rows":rows,"labs":labs,"lines":lines,"alerts":alerts,
            "tests":"; ".join(dict.fromkeys(tests)),
            "date":dates[0] if len(set(dates))==1 else ""}
