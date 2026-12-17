import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web_app import app


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)
