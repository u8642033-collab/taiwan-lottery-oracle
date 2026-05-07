import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.data_loader import load_game_dataframe
from services.data_validator import validate_dataframe

games = ["威力彩", "大樂透", "今彩539"]
report = {g: validate_dataframe(g, load_game_dataframe(g)) for g in games}
(ROOT / "status" / "latest_validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
