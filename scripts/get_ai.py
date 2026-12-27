"""Download the two AI models and the program that runs the bigger one, and check each file's fingerprint.

    python scripts/get_ai.py            everything (about 3 GB)
    python scripts/get_ai.py --small    only the question-understanding model (135 MB)
"""
import hashlib
import platform
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
HF, GH = "https://huggingface.co/", "https://github.com/ggml-org/llama.cpp/releases/download/b13721/llama-b13721-bin-"
SMALL = [(HF + "Xenova/multilingual-e5-small/resolve/main/onnx/model_quantized.onnx", DATA / "model" / "model_quantized.onnx", "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193"),
         (HF + "Xenova/multilingual-e5-small/resolve/main/tokenizer.json", DATA / "model" / "tokenizer.json", "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39")]
GEMMA = (HF + "ggml-org/gemma-4-E2B-it-GGUF/resolve/main/gemma-4-E2B-it-Q4_0.gguf", DATA / "llm" / "gemma-4-E2B-it-Q4_0.gguf", "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52")
RUNNER = {("Windows", "AMD64"): ("win-vulkan-x64.zip", "3f70ff3e095674ff18579206c09eaf1a19f662b59fdea535fca6d7a589bdc2f5"),
          ("Linux", "x86_64"): ("ubuntu-x64.tar.gz", "c88b424a2f51751706c078811b5927c11c2d7d22b720678470d06caf86cad8ac"),
          ("Linux", "aarch64"): ("ubuntu-arm64.tar.gz", "9d7982929cde4d9c021c6792e5a0cee1716bb1ca6a0d4653776595e248de7e91")}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while part := f.read(1 << 20):
            h.update(part)
    return h.hexdigest()


def get(url, to, want):
    if to.exists() and sha(to) == want:
        return print("Already here:", to.name)
    to.parent.mkdir(parents=True, exist_ok=True)
    part, size, seen = to.with_name(to.name + ".part"), 0, -1
    with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        while data := r.read(1 << 20):
            f.write(data)
            size += len(data)
            if total and size * 10 // total != seen:
                seen = size * 10 // total
                print(f"{to.name}: {seen * 10}%", flush=True)
    if sha(part) != want:
        part.unlink()
        sys.exit(f"{to.name} did not arrive correctly. Please run this again.")
    part.replace(to)


def runner():
    here = (platform.system(), platform.machine())
    if here not in RUNNER:
        return print(f"No ready-made runner for {here}. The app will work without the writing AI.")
    name, want = RUNNER[here]
    out = DATA / "llm" / "bin"
    with tempfile.TemporaryDirectory() as tmp:
        pack = Path(tmp) / name
        get(GH + name, pack, want)
        box = Path(tmp) / "x"
        if name.endswith(".zip"):
            with zipfile.ZipFile(pack) as z:
                z.extractall(box)
        else:
            with tarfile.open(pack) as t:
                t.extractall(box, filter="data")
        out.mkdir(parents=True, exist_ok=True)
        for f in box.rglob("*"):
            if f.is_file() and (f.name in ("llama-server", "llama-server.exe") or f.suffix == ".dll" or ".so" in f.name or f.name.upper().startswith("LICENSE")):
                shutil.copy2(f, out / f.name)
    print("Runner ready:", out)


if __name__ == "__main__":
    for item in SMALL:
        get(*item)
    if "--small" not in sys.argv:
        runner()
        get(*GEMMA)
    print("Done. Start the app with: python run.py")
