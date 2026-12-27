"""Machine learning: what is this person asking about?

1. A downloaded neural language model (multilingual-e5-small, MIT licence, data/model) turns a question into numbers
   that stand for its meaning. It knows Tamil and English. It runs on this computer; questions are not sent anywhere.
2. A small classifier, trained here on data/topics.txt, picks the topic from those numbers.
It only chooses the topic. It never writes an answer or an amount, so it cannot make up either.
What it learned is kept in data/model/topics.npz and is learned again whenever topics.txt changes.
Without the downloaded model the app still works, with a simpler letter-based classifier that understands less.
"""
import hashlib
import logging
import re
import threading
from functools import lru_cache
from pathlib import Path

from . import catalog
from .extract import AREAS, NUM

FILE = Path(__file__).resolve().parent.parent / "data" / "topics.txt"
MODEL = FILE.parent / "model"
SAVED = 2  # raise this when the code below changes what is learned
_lock = threading.RLock()
SURE = 0.30  # below this the app says it is not certain and offers the closest topics


@lru_cache(1)
def topics():
    """{id: {"ask": [...], "en": str, "ta": str, "chips": [(en, ta, send)]}}"""
    out, cur = {}, None
    for line in FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("@"):
            cur = out.setdefault(line[1:].strip(), {"ask": [], "en": "", "ta": "", "chips": []})
        elif line.startswith("? "):
            cur["ask"].append(line[2:].strip())
        elif line[:3] in ("en:", "ta:"):
            cur[line[:2]] = line[3:].strip().replace("\\n", "\n").replace('\\"', '"')
        elif line.startswith("chips:"):
            cur["chips"].append(tuple(line[6:].strip().split("|")))
    return out


def plain(text):
    """Replace the business, the area and amounts by one word each, so one example teaches every business."""
    low = " " + text.lower().strip() + " "
    for words in catalog.hits(low).values():
        for _, w in words:
            low = re.sub(re.escape(w) if w[0] > "z" else rf"(?<![a-z]){re.escape(w)}[a-z]*", " biz ", low)
    for ws in AREAS.values():
        for w in ws:
            low = low.replace(w, " area ")
    low = re.sub(r"\bbiz(\s+(biz|shop|centre|center|stall|business|service|company|work|கடை|தொழில்)\b)+", "biz", NUM.sub(" num ", low))
    return re.sub(r"[^a-z\u0B80-\u0BFF ]+", " ", low).strip()


def examples():
    rows = [(q, k) for k, v in topics().items() for q in v["ask"]]
    return [q for q, _ in rows], [k for _, k in rows]


def _fill(q):
    return re.sub(r"\bBIZ\b", "bakery", re.sub(r"\bAREA\b", "Fairlands", re.sub(r"\bNUM\b", "5000", q, flags=re.I), flags=re.I), flags=re.I)


@lru_cache(1)
def _net():
    """The language model, or None if it was not downloaded."""
    if not (MODEL / "model_quantized.onnx").exists():
        return None
    import onnxruntime as ort
    from tokenizers import Tokenizer
    o = ort.SessionOptions()
    o.intra_op_num_threads = 2
    return Tokenizer.from_file(str(MODEL / "tokenizer.json")).compile(), ort.InferenceSession(str(MODEL / "model_quantized.onnx"), o, providers=["CPUExecutionProvider"])


def _embed(texts):
    import numpy as np
    tok, net = _net()
    out = []
    for i in range(0, len(texts), 32):
        ids = [list(e.ids)[:96] for e in tok.encode_batch(["query: " + t for t in texts[i:i + 32]])]
        n = max(map(len, ids))
        x = np.array([r + [1] * (n - len(r)) for r in ids], dtype=np.int64)
        m = (x != 1).astype(np.int64)
        h = net.run(None, {"input_ids": x, "attention_mask": m, "token_type_ids": x * 0})[0]
        v = (h * m[..., None]).sum(1) / m.sum(1, keepdims=True)
        out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.vstack(out)


def features(qs):
    """Each question twice: as written, and with the business, area and amount replaced by common ones."""
    import numpy as np
    return np.hstack([_embed([_fill(plain(q)) or q for q in qs]), _embed([_fill(q).lower() for q in qs])])


def classifier():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=3000, class_weight="balanced"))


def simple():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    return make_pipeline(TfidfVectorizer(preprocessor=plain, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True), LogisticRegression(C=30, max_iter=2000))


@lru_cache(1)
def model():
    """A function: list of questions -> (topic names, table of probabilities)."""
    import numpy as np
    x, y = examples()
    if not _net():
        logging.getLogger("anubhav").warning("Language model not found in data/model; using the simple classifier")
        m = simple().fit(x, y)
        return lambda qs: (m.classes_, m.predict_proba(qs))
    key = hashlib.sha256(repr((SAVED, x, y, [plain(q) for q in x])).encode()).hexdigest()
    f = MODEL / "topics.npz"
    w = dict(np.load(f)) if f.exists() else {}
    if str(w.get("key")) != key:
        m = classifier().fit(features(x), y)
        s, c = m[0], m[1]
        w = {"key": np.array(key), "names": np.array([str(n) for n in c.classes_]), "a": c.coef_ / s.scale_, "b": c.intercept_ - (c.coef_ * s.mean_ / s.scale_).sum(1)}
        np.savez(f, **w)

    def run(qs):
        z = features(qs) @ w["a"].T + w["b"]
        z = np.exp(z - z.max(1, keepdims=True))
        return w["names"], z / z.sum(1, keepdims=True)
    return run


@lru_cache(1)
def _known():
    return {plain(q): k for q, k in zip(*examples())}


@lru_cache(2048)
def guess(text, n=3):
    """[(topic, how sure from 0 to 1)], best first. A question copied from topics.txt is always recognised."""
    with _lock:
        names, p = model()([text])
    best = [(str(names[i]), float(p[0][i])) for i in p[0].argsort()[::-1][:n + 1]]
    k = _known().get(plain(text))
    if k:
        best = [(k, 1.0)] + [b for b in best if b[0] != k]
    return best[:n]


def warm():
    """Load in the background, so the first question is not slow."""
    threading.Thread(target=lambda: guess("hello"), daemon=True).start()
