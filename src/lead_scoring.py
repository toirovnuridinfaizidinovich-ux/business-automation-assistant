from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR.parent / "data" / "events.csv"

def load_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    df = pd.read_csv(path)
    return df


def build_model():
    df = load_data(DATA_PATH)

    # Бинарный таргет: lead_won = 1, lead_lost = 0
    df["target"] = (df["status"] == "lead_won").astype(int)

    feature_cols = ["event_type", "channel", "city", "client_budget", "team_size"]
    X = df[feature_cols]
    y = df["target"]

    cat_cols = ["event_type", "channel", "city"]
    num_cols = ["client_budget", "team_size"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("num", StandardScaler(), num_cols),
        ]
    )

    model = LogisticRegression(max_iter=1000)

    clf = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    return clf, acc


def ask_lead_features():
    print("=== New lead input ===")
    event_type = input("event_type (wedding/corporate/kids_party/concert): ").strip()
    channel = input("channel (instagram/vk/website/word_of_mouth): ").strip()
    city = input("city (Kazan/Moscow/Innopolis/Samara): ").strip()

    try:
        client_budget = int(input("client_budget (RUB): ").strip())
    except ValueError:
        client_budget = 200_000

    try:
        team_size = int(input("team_size (people): ").strip())
    except ValueError:
        team_size = 10

    data = {
        "event_type": [event_type],
        "channel": [channel],
        "city": [city],
        "client_budget": [client_budget],
        "team_size": [team_size],
    }
    return pd.DataFrame(data)


def main():
    print("Training lead scoring model...")
    clf, acc = build_model()
    print(f"Model trained. Test accuracy: {acc:.3f}")

    while True:
        X_new = ask_lead_features()
        proba = clf.predict_proba(X_new)[0, 1]
        print(f"Estimated win probability: {proba * 100:.1f}%")

        again = input("Evaluate another lead? (y/n): ").strip().lower()
        if again != "y":
            break


if __name__ == "__main__":
    main()