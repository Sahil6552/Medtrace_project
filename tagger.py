"""Word-level field classifier, independent of the line classifier and field regexes."""
from pathlib import Path
import json
import re
from functools import lru_cache

TOKEN = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]+|[^\s]", re.UNICODE)
PATH = Path(__file__).parent / "models" / "tokens.json"


def describe(words, i):
    """Current token, shape and context. Numeric values share a vocabulary entry."""
    def token(j):
        if j < 0:
            return "<start>"
        if j >= len(words):
            return "<end>"
        return "#" if words[j][0].isdigit() else words[j].casefold()

    return {
        "w=" + token(i): 1,
        "prev=" + token(i-1): 1,
        "next=" + token(i+1): 1,
        "before=" + token(i-2): 1,
        "after=" + token(i+2): 1,
        "shape=" + ("title" if words[i].istitle() else "lower" if words[i].islower() else "other"): 1,
        "first": int(i == 0),
        "second": int(i == 1),
    }


@lru_cache(maxsize=1)
def model():
    return json.loads(PATH.read_text(encoding="utf-8"))


def predict(words):
    data = model()
    for i in range(len(words)):
        scores = data["bias"].copy()
        for feature, value in describe(words, i).items():
            for j, weight in enumerate(data["weights"].get(feature, ())):
                scores[j] += value * weight
        yield data["labels"][max(range(len(scores)), key=scores.__getitem__)]


def spans(line):
    """Return only exact, contiguous source fragments. Never auto-fill the review."""
    tokens = list(TOKEN.finditer(line))
    words = [m.group() for m in tokens]
    result = []
    previous = "other"
    for m, label in zip(tokens, predict(words)):
        if label != "other":
            if previous == label:
                result[-1]["end"] = m.end()
            else:
                result.append({"field": label, "start": m.start(), "end": m.end()})
        previous = label
    for item in result:
        item["text"] = line[item.pop("start"):item.pop("end")]
    return result
