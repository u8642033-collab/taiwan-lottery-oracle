from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    print("此環境未串接圖片生成模型。請先使用 generate_character_prompts.py 產生 prompt；產圖後放入 static/generated/onepiece_posters/images/，並將 manifest available 改為 true。")

