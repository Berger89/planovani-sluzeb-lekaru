import os
import sys
import json
import time
import logging

from config import Config
from scheduler import SchedulerApp


def setup_logging(base_dir: str):
    logs_dir = os.path.join(base_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, f"run_{int(time.time())}_{os.getpid()}.log")
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    setup_logging(base_dir)
    config_path = os.path.join(base_dir, "Data", "config.json")

    try:
        cfg = Config(config_path)
    except FileNotFoundError:
        msg = f"Chyba: Konfigurační soubor nebyl nalezen: {config_path}"
        logging.error(msg)
        print(msg)
        sys.exit(1)
    except json.JSONDecodeError as e:
        msg = f"Chyba: Soubor config.json má neplatný formát JSON (řádek {e.lineno}, sloupec {e.colno})."
        logging.error(msg)
        print(msg)
        sys.exit(1)
    except (KeyError, ValueError, TypeError) as e:
        msg = f"Chyba v obsahu konfigurace: {e}"
        logging.error(msg)
        print(msg)
        sys.exit(1)

    app = SchedulerApp(cfg)
    app.run_cli()