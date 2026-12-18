"""Las pruebas importan el motor de la demo (demo/) y los scripts numerados (scripts/)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for carpeta in ("demo", "scripts"):
    sys.path.insert(0, str(ROOT / carpeta))
