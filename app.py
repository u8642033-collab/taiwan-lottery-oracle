from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, url_for

load_dotenv(Path(__file__).resolve().parent / ".env")

from services.character_asset_service import select_character
from services.data_loader import load_status
from services.data_updater import DataUpdater
from services.datetime_fortune_service import generate_datetime_fortune_numbers
from services.lottery_config import LOTTERY_SPECS
from services.lottery_config import normalize_game
from services.oracle_service import OracleService
from services.recommendation_service import DISCLAIMER, RecommendationService
from services.visualizer_service import build_visualization

app = Flask(__name__)
rec_service = RecommendationService()


def _parse_numbers(value):
    if isinstance(value, list):
        return [int(x) for x in value if str(x).strip() != ""]
    return [int(x.strip()) for x in str(value or "").replace("，", ",").split(",") if x.strip()]


def _recommend_payload(data):
    game = normalize_game(data.get("game", "威力彩"))
    mode = data.get("mode", "random")
    strategy = data.get("strategy", "mixed")
    if mode == "history":
        result = rec_service.generate_by_history(game, strategy)
    elif mode == "manual":
        result = rec_service.complete_user_numbers(game, _parse_numbers(data.get("user_numbers", [])), strategy)
    elif mode == "oracle":
        return _oracle_payload(data)
    else:
        result = rec_service.generate_random(game)
    return {
        "ok": True,
        "game": game,
        "mode": mode,
        "result": result,
        "datetime_fortune": generate_datetime_fortune_numbers(game),
        "warnings": result.get("warnings", []),
        "disclaimer": DISCLAIMER,
    }


def _oracle_payload(data):
    game = normalize_game(data.get("game", "威力彩"))
    oracle_numbers = _parse_numbers(data.get("oracle_numbers", [])) or [7, 18, 29]
    question = data.get("question", "這次適合小額參與嗎？")
    background = data.get("background", "")
    visual_style = data.get("visual_style", "")

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_oracle = pool.submit(
            rec_service.generate_oracle_numbers,
            game=game, oracle_numbers=oracle_numbers,
            question=question, background=background, visual_style=visual_style,
        )
        f_fortune = pool.submit(generate_datetime_fortune_numbers, game)
        lottery_bundle = f_oracle.result()
        datetime_fortune = f_fortune.result()

    oracle_result = lottery_bundle["oracle_result"]
    mood = {"成": "energetic", "條件成立才成": "tactical", "不成": "calm", "不建議": "mysterious"}.get(oracle_result["judgment"])
    return {
        "ok": True,
        "game": game,
        "mode": "oracle",
        "lottery_result": lottery_bundle["lottery_result"],
        "oracle_result": oracle_result,
        "datetime_fortune": datetime_fortune,
        "selected_character": select_character(mood),
        "visualization": lottery_bundle["visualization"],
        "warnings": lottery_bundle["lottery_result"].get("warnings", []),
        "disclaimer": DISCLAIMER,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    payload = None
    if request.method == "POST":
        form = request.form.to_dict()
        form["user_numbers"] = form.get("user_numbers", "")
        form["oracle_numbers"] = form.get("oracle_numbers", "")
        try:
            payload = _oracle_payload(form) if form.get("mode") == "oracle" else _recommend_payload(form)
            if "oracle_result" not in payload:
                oracle = OracleService().cast("這組號碼的參與態度？", [3, 8, 21], "", "米白金色命格解析卡風")
                payload["oracle_result"] = oracle
                payload["visualization"] = build_visualization(oracle)
                payload["lottery_result"] = payload.pop("result", payload.get("lottery_result"))
                payload["selected_character"] = select_character("tactical")
        except Exception as e:
            payload = {"ok": False, "error": str(e), "disclaimer": DISCLAIMER}
    return render_template("index.html", specs=LOTTERY_SPECS, data_status=load_status(), payload=payload)


@app.post("/api/recommend")
def api_recommend():
    try:
        return jsonify(_recommend_payload(request.get_json(force=True)))
    except Exception as e:
        return jsonify({"ok": False, "error": str(e), "disclaimer": DISCLAIMER}), 400


@app.post("/api/oracle")
def api_oracle():
    try:
        return jsonify(_oracle_payload(request.get_json(force=True)))
    except Exception as e:
        return jsonify({"ok": False, "error": str(e), "disclaimer": DISCLAIMER}), 400


@app.post("/api/update-data")
def api_update_data():
    try:
        return jsonify({"ok": True, "status": DataUpdater().fetch(["威力彩", "大樂透", "今彩539"], date(date.today().year - 15, date.today().month, date.today().day), date.today())})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e), "status": load_status()}), 500


@app.get("/api/data-status")
def api_data_status():
    return jsonify(load_status())


@app.get("/result")
def sample_result():
    payload = _oracle_payload({"game": "威力彩", "question": "今天適合買威力彩嗎？", "oracle_numbers": [7, 18, 29], "visual_style": "水墨金箔風"})
    return render_template("result.html", payload=payload)


@app.post("/result")
def result():
    form = request.form.to_dict()
    form["user_numbers"] = form.get("user_numbers", "")
    form["oracle_numbers"] = form.get("oracle_numbers", "")
    payload = _oracle_payload(form) if form.get("mode") == "oracle" else _recommend_payload(form)
    if "oracle_result" not in payload:
        oracle = OracleService().cast("這組號碼的參與態度？", [3, 8, 21], "", "米白金色命格解析卡風")
        payload["oracle_result"] = oracle
        payload["visualization"] = build_visualization(oracle)
        payload["lottery_result"] = payload["result"]
        payload["selected_character"] = select_character("tactical")
    return render_template("result.html", payload=payload)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
