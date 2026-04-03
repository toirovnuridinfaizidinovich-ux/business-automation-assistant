import csv
import random
from datetime import datetime, timedelta

OUTPUT_FILE = "events.csv"
N_ROWS = 500
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

EVENT_TYPES = ["wedding", "corporate", "kids_party", "concert"]
CHANNELS = ["instagram", "vk", "website", "word_of_mouth"]
CITIES = ["Kazan", "Moscow", "Innopolis", "Samara"]


def random_date(start_days_ago=365, end_days_ahead=30):
    start = datetime.now() - timedelta(days=start_days_ago)
    end = datetime.now() + timedelta(days=end_days_ahead)
    delta = end - start
    return (start + timedelta(days=random.randint(0, delta.days))).date().isoformat()


def generate_row(event_id: int):
    event_type = random.choice(EVENT_TYPES)
    channel = random.choice(CHANNELS)
    city = random.choice(CITIES)
    event_date = random_date()

    base_budget = {
        "wedding": 300_000,
        "corporate": 200_000,
        "kids_party": 80_000,
        "concert": 500_000,
    }[event_type]

    client_budget = int(random.gauss(base_budget, base_budget * 0.3))
    client_budget = max(30_000, client_budget)

    # вероятность закрытия сделки
    p_win = 0.6
    if channel == "word_of_mouth":
        p_win += 0.2
    if event_type == "concert":
        p_win -= 0.1

    won = random.random() < p_win
    status = "lead_won" if won else "lead_lost"

    if won:
        deal_amount = int(client_budget * random.uniform(0.9, 1.2))
        team_size = {
            "wedding": random.randint(8, 15),
            "corporate": random.randint(6, 12),
            "kids_party": random.randint(4, 8),
            "concert": random.randint(15, 30),
        }[event_type]
    else:
        deal_amount = 0
        team_size = 0

    prep_days_before = {
        "wedding": 14,
        "corporate": 10,
        "kids_party": 5,
        "concert": 21,
    }[event_type]

    return {
        "event_id": event_id,
        "event_date": event_date,
        "event_type": event_type,
        "client_budget": client_budget,
        "deal_amount": deal_amount,
        "status": status,
        "channel": channel,
        "city": city,
        "team_size": team_size,
        "prep_days_before": prep_days_before,
    }

def main():
    fieldnames = [
        "event_id",
        "event_date",
        "event_type",
        "client_budget",
        "deal_amount",
        "status",
        "channel",
        "city",
        "team_size",
        "prep_days_before",
    ]

    with open(OUTPUT_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for event_id in range(1, N_ROWS + 1):
            row = generate_row(event_id)
            writer.writerow(row)

    print(f"Generated {N_ROWS} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()