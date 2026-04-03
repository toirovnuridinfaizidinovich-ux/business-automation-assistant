import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent


def run_python(script_name: str):
    subprocess.run([sys.executable, str(BASE_DIR / script_name)], check=False)


def main():
    while True:
        print("=== Business Assistant: Events ===")
        print("1) Generate synthetic events data")
        print("2) Create business report")
        print("3) Lead scoring (evaluate new leads)")
        print("4) Exit")

        choice = input("Choose action (1/2/3/4): ").strip()

        if choice == "1":
            run_python("generate_events_data.py")
        elif choice == "2":
            run_python("event_business_report.py")
        elif choice == "3":
            run_python("lead_scoring.py")
        elif choice == "4":
            print("Exiting assistant.")
            break
        else:
            print("Unknown choice, try again.")


if __name__ == "__main__":
    main()