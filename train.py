"""Train a line classifier on generated fictional records. Optional developer step."""
from pathlib import Path
import json, random
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from features import vector

ROOT = Path(__file__).resolve().parent

def examples(held_out=False):
    # Different names and document layouts on the two sides of the split.
    rng=random.Random(708 if held_out else 35)
    names=['Sample Elm','Trial Violet','Example G'] if held_out else ['Demo Red','Demo Blue','Example W','Sample Maple','Trial Q','Sample Teal']
    tests=['Example screen','Panel K','Trial analysis'] if held_out else ['Demo panel','Example panel','Mock assay','Sample marker']
    for i in range(48 if held_out else 180):
        n=rng.choice(names)
        amt=str(rng.randrange(1,200))+rng.choice([' mg',' mcg',' ml',' units'])
        f=rng.choice(['once daily','twice daily','nightly','every morning','every 8 hours','1-0-1','at bedtime'])
        d=str(rng.randrange(1,22))+rng.choice([' days',' weeks'])
        test=rng.choice(tests)
        day=f"2026-{1+i%12:02}-{1+i%28:02}"
        if held_out:
            med=[f"{n} | {amt} | {f} | {d}",f"Drug: {n} {amt} {f}",f"Tablet {n} {amt} for {d}", f"{n} {amt}"][i%4]
            lab=f"{rng.choice(['Tests','Investigation','Blood work'])} - {test}"
            dt=f"Issued {day}"
            other=rng.choice(['Do not rely on this example','Visit summary','Review again in 12 days','Office hours: 9 to 5','Lab date pending','Clear copy required','Daily check-in'])
        else:
            med=[f"{n} {amt} {f} for {d}",f"Rx: {n} {amt}",f"Medicine: {n} {f} {d}",f"Cap. {n} {amt} {f}", f"{n}  {amt}  {f}  {d}",f"Tab {n} {amt}"][i%6]
            lab=f"{rng.choice(['Test','Tests','Labs','Investigations','Lab test','Screening'])}: {test}"
            dt=f"{rng.choice(['Date', 'Prescription date','Written'])}: {day}"
            other=rng.choice(['Sample Clinic','Training document','Appointment only','Patient: Test Example','Return in 7 days','Notes: sample only','Ref SC-55','Name / Strength / Frequency / Duration','Follow-up in 2 weeks','Signature','Contact office','Patient Registration'])
        yield from [('medicine',med),('test',lab),('date',dt),('other',other)]

def main():
    train=list(examples())
    hold=list(examples(True))
    encoder=DictVectorizer(sparse=False)
    X=encoder.fit_transform([vector(text) for _,text in train])
    clf=LogisticRegression(max_iter=500,random_state=12)
    clf.fit(X,[y for y,_ in train])
    pred=clf.predict(encoder.transform([vector(t) for _,t in hold]))
    print('Synthetic template check only. This does not measure handwriting or clinical accuracy.')
    print(classification_report([y for y,_ in hold],pred,zero_division=0,digits=3))
    model={'format':1,'labels':clf.classes_.tolist(),'bias':clf.intercept_.tolist(),
           'weights':{name:w.tolist() for name,w in zip(encoder.get_feature_names_out(),clf.coef_.T)},
           'training_rows':len(train)}
    (ROOT/'models/lines.json').write_text(json.dumps(model,indent=1)+'\n',encoding='utf-8')
if __name__=='__main__':
    main()
