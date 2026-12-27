"""Start Anubhav:  python run.py   then open http://localhost:5050"""
import os

from waitress import serve

from anubhav import local_ai, understand
from anubhav.server import create_app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print(f"Anubhav is running at http://localhost:{port}", flush=True)
    understand.warm()
    local_ai.warm()
    serve(create_app(), host=os.environ.get("HOST", "127.0.0.1"), port=port, threads=8)
