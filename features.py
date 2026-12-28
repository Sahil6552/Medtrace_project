"""The only information the line classifier sees. No stored patient names."""
import re

UNITS = r"(?:mcg|mg|ml|g|iu|units?|tablets?|capsules?|drops?|puffs?)"
STRENGTH = re.compile(r"(?<![\w.])(?:\d+(?:\.\d+)?|\.\d+)\s*"+UNITS+r"\b",re.I)
DURATION = re.compile(r"\b(?:\d+|one|two|three|five|seven|ten)\s*(?:days?|weeks?|months?)\b",re.I)
FREQUENCY = re.compile(r"\b(?:(?:once|twice|three times|four times|\d+ times?)\s+(?:a day|daily|per day)|every\s+(?:\d+\s+hours?|morning|evening|night|other day|day)|morning and night|daily|nightly|weekly|at bedtime|as needed)\b|(?<![\d-])[01]-[01]-[01](?![\d-])",re.I)
TEST = re.compile(r"^(?:lab(?:s| tests?)?|tests?|investigations?|screening|blood work)\s*[:\-]\s*",re.I)
MED = re.compile(r"^(?:med(?:icine)?|medication|rx|tab(?:let)?|caps?(?:ule)?|syrup|drug)\s*[:.\-]?\s+",re.I)
DATE = re.compile(r'\b(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})\b')

def vector(line):
    """Shared by the trainer and the small, dependency-free inference engine."""
    tokens=re.findall(r"[a-z]+|\d+",line.lower())
    words=["#" if t.isdigit() else t for t in tokens]
    result={"word="+w:1 for w in words}
    if words:
        result["first="+words[0]]=1
    for label,pattern in [('amount', STRENGTH), ('frequency', FREQUENCY), ('duration', DURATION),
                          ('test_label',TEST), ('med_label',MED), ('date',DATE)]:
        if pattern.search(line.strip()):
            result['has_'+label]=2
    return result
