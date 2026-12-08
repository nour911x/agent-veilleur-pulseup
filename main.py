import argparse
import time

from veilleur.agent import run_once
from veilleur.config import RUN_INTERVAL_MINUTES


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent veilleur PulseUp")
    parser.add_argument("--once", action="store_true", help="une seule exécution puis arrêt")
    args = parser.parse_args()

    while True:
        try:
            run_once()
        except Exception as error:
            print(f"exécution interrompue : {error}")
        if args.once:
            break
        time.sleep(RUN_INTERVAL_MINUTES * 60)


if __name__ == "__main__":
    main()
