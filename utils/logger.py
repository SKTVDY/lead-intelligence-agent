import logging
from pathlib import Path

def configure():
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.FileHandler("logs/execution.log", encoding="utf-8"), logging.StreamHandler()])
