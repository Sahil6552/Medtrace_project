"""Generate labelled lines with a reproducible split. No scans enter training."""
import json
import random
from tagger import TOKEN, PATH, describe, model, predict


def examples(held_out=False):
    rng = random.Random(912 if held_out else 870)
    names = ["Cloud Elm", "Pearl", "Mint O"] if held_out else [
        "Demo Blue", "Example Maple", "Sample Sky", "Trial W", "Test Oak", "Indigo", "Trial Sun A"
    ]
    for i in range(120 if held_out else 600):
        prefix = rng.choice(["", "", "Medicine:", "Tab.", "Rx:"] if not held_out else ["", "Capsule", "Drug:"])
        strength = str(rng.randint(1, 50)) + rng.choice([" mg", " ml", " mcg", "mg", " units"])
        freq = rng.choice(["once daily", "twice a day", "three times daily", "every morning",
                           "at bedtime", "weekly", "every 8 hours", "twice daily", "nightly", "daily"])
        if i % 2:
            freq = freq.capitalize()
        duration = str(rng.randint(2, 15)) + rng.choice([" days", " weeks"])
        sep = " | " if (i % 3 == 0) else " "
        fields = [("other", prefix), ("name", rng.choice(names))]
        if i % 9:
            fields.append(("strength", strength))
        if i % 7:
            fields.append(("frequency", freq))
        if i % 6:
            if i % 2:
                fields.append(("other", "for"))
            fields.append(("duration", duration))
        words, labels = [], []
        for kind, text in fields:
            if not text:
                continue
            if words and sep.strip():
                words.append("|")
                labels.append("other")
            for part in TOKEN.findall(text):
                words.append(part)
                labels.append(kind)
        yield words, labels


def evaluate():
    from sklearn.metrics import f1_score
    truth, predicted = [], []
    exact = 0
    holdout = list(examples(True))
    for words, labels in holdout:
        guesses = list(predict(words))
        truth.extend(labels)
        predicted.extend(guesses)
        exact += int(guesses == labels)
    return {"unseen_name_lines": len(holdout), "tokens": len(truth), "all_tokens_correct_lines": exact,
            "token_macro_f1": round(f1_score(truth, predicted, average="macro"), 4)}


def main():
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    train = list(examples())
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform([describe(words,i) for words,_ in train for i in range(len(words))])
    y = [label for _,labels in train for label in labels]
    clf = LogisticRegression(max_iter=400, random_state=123).fit(x,y)
    data = {"format": 1, "training_lines": len(train), "training_tokens": len(y),
            "labels": clf.classes_.tolist(), "bias": clf.intercept_.tolist(),
            "weights": {k:v.tolist() for k,v in zip(vectorizer.get_feature_names_out(), clf.coef_.T)}}
    PATH.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    model.cache_clear()
    print("Synthetic field tagging only", evaluate())


if __name__ == "__main__":
    main()
