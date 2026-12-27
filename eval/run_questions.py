"""How often does Anubhav pick the right topic for a question it has never seen?
All questions, for learning and for testing, were written by the developer. Real founders will ask differently.
Run: python eval/run_questions.py          (add 1 for the first set, "compare" to try other models too)
"""
import pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); sys.stdout.reconfigure(encoding="utf-8"); warnings.filterwarnings("ignore")
from anubhav import understand as u

SETS = {"1": "unseen_questions.txt", "2": "unseen_questions_2.txt"}  # set 1 was looked at while improving; set 2 was not
rows = [l.split("|", 1) for l in pathlib.Path(__file__).with_name(SETS[next((a for a in sys.argv if a in SETS), "2")]).read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
x, y = u.examples()
assert not {q for _, q in rows} & {q for v in u.topics().values() for q in v["ask"]}, "a test question is also a training question"
if "compare" in sys.argv:
    import numpy as np
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    cv, y_ = StratifiedKFold(5, shuffle=True, random_state=1), np.array(y)
    for name, m, xs in (("letters only", u.simple(), x), ("language model", u.classifier(), u.features(x))):
        p = cross_val_predict(m, xs, y_, cv=cv, method="predict_proba"); names = np.unique(y_); hit, conf = names[p.argmax(1)] == y_, p.max(1)
        print(f"{name}: 5-fold on training questions {hit.mean():.1%}. " + "  ".join(f"sure>{s}: {(conf > s).mean():.0%} of them, {hit[conf > s].mean():.0%} right" for s in (.2, .3, .4, .5)))
t = time.time(); u.guess("hello"); t = time.time() - t
top1 = top3 = sure = sure_ok = 0
for want, q in rows:
    g = u.guess(q); ok = g[0][0] == want
    top1 += ok; top3 += want in [k for k, _ in g]; sure += g[0][1] >= u.SURE; sure_ok += ok and g[0][1] >= u.SURE
    if not ok: print(f"  {want} <- {g[0][0]} {g[0][1]:.2f}, {g[1][0]} {g[1][1]:.2f} | {q}")
n = len(rows)
print(f"\nReady after learning from {len(x)} questions in {len(set(y))} topics; start-up {t:.1f} s\nUnseen: {n}. Right first time {top1/n:.0%}. In the first three {top3/n:.0%}. Sure about {sure}, and right on {sure_ok/sure:.0%} of those")
