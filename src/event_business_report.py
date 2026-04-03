from datetime import datetime
from pathlib import Path
import pandas as pd
# ... остальное как было

BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR.parent / "data" / "events.csv"
REPORTS_DIR = BASE_DIR.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

def load_events(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    df = pd.read_csv(DATA_PATH)
    return df


def build_report(df: pd.DataFrame) -> str:
    lines = []

    today_str = datetime.now().date().isoformat()
    lines.append(f"Отчёт за {today_str}")
    lines.append("")

    total_leads = len(df)
    won_leads = (df["status"] == "lead_won").sum()
    conversion_rate = won_leads / total_leads * 100 if total_leads > 0 else 0

    lines.append(f"Total leads: {total_leads}")
    lines.append(f"Won leads: {won_leads}")
    lines.append(f"Conversion rate: {conversion_rate:.1f}%")
    lines.append("")

    revenue_total = df["deal_amount"].sum()
    lines.append(f"Total revenue: {revenue_total:,.0f} RUB")
    lines.append("")

    # === Сезонность по месяцам ===
    df_copy = df.copy()
    df_copy["event_date"] = pd.to_datetime(df_copy["event_date"])
    df_copy["year_month"] = df_copy["event_date"].dt.to_period("M").astype(str)

    today = datetime.now().date()
    current_ym = today.strftime("%Y-%m")

    won_df_all = df_copy[df_copy["status"] == "lead_won"]

    # Прошлые и текущий месяц
    past_months = won_df_all[won_df_all["year_month"] <= current_ym]
    past_monthly = (
        past_months.groupby("year_month")
        .agg(
            revenue=("deal_amount", "sum"),
            deals=("event_id", "count"),
        )
        .sort_index()
    )

    lines.append("=== Revenue by month (history, won deals) ===")
    for ym, row in past_monthly.iterrows():
        lines.append(
            f"{ym}: {row['revenue']:,.0f} RUB ({int(row['deals'])} deals)"
        )
    lines.append("")

    # Будущие месяцы как отдельный блок "предсказаний"
    future_months = won_df_all[won_df_all["year_month"] > current_ym]
    future_monthly = (
        future_months.groupby("year_month")
        .agg(
            revenue=("deal_amount", "sum"),
            deals=("event_id", "count"),
        )
        .sort_index()
    )

    if not future_monthly.empty:
        lines.append("=== Предстоящие месяцы (уже проданные события) ===")
        for ym, row in future_monthly.iterrows():
            lines.append(
                f"{ym}: {row['revenue']:,.0f} RUB ({int(row['deals'])} deals)"
            )
        lines.append("")

    # === Revenue by channel ===
    lines.append("=== Revenue by channel ===")
    revenue_by_channel = (
        df.groupby("channel")["deal_amount"].sum().sort_values(ascending=False)
    )
    for channel, amount in revenue_by_channel.items():
        lines.append(f"{channel}: {amount:,.0f} RUB")
    lines.append("")

    # === Average deal by event type (only won) ===
    lines.append("=== Average deal by event type (only won) ===")
    won_df = df[df["status"] == "lead_won"]
    avg_deal_by_type = (
        won_df.groupby("event_type")["deal_amount"].mean().sort_values(ascending=False)
    )
    for event_type, avg_amount in avg_deal_by_type.items():
        lines.append(f"{event_type}: {avg_amount:,.0f} RUB")
    lines.append("")

    # === Ближайшие события и задачи ===
    df_tasks = df_copy.copy()
    df_tasks["prep_start_date"] = df_tasks["event_date"] - pd.to_timedelta(
        df_tasks["prep_days_before"], unit="D"
    )

    next_7 = today + pd.Timedelta(days=7)

    # События ближайшей недели
    upcoming = df_tasks[
        (df_tasks["event_date"].dt.date >= today)
        & (df_tasks["event_date"].dt.date <= next_7)
        & (df_tasks["status"] == "lead_won")
    ].sort_values("event_date")

    lines.append("=== Upcoming events (next 7 days) ===")
    if upcoming.empty:
        lines.append("No events in the next 7 days.")
    else:
        for _, row in upcoming.iterrows():
            lines.append(
                f"{row['event_date'].date()} | {row['event_type']} | "
                f"{row['city']} | deal={int(row['deal_amount']):,} RUB"
            )
    lines.append("")

    # Задачи на сегодня (начать подготовку)
    today_tasks = df_tasks[
        (df_tasks["prep_start_date"].dt.date == today)
        & (df_tasks["status"] == "lead_won")
    ].sort_values("event_date")

    lines.append("=== Tasks for today (start preparation) ===")
    if today_tasks.empty:
        lines.append("No prep tasks for today.")
    else:
        for _, row in today_tasks.iterrows():
            lines.append(
                f"Start prep for event {row['event_id']} "
                f"({row['event_type']} on {row['event_date'].date()}, "
                f"{row['city']})"
            )
    lines.append("")

    # === Channel performance (conversion) ===
    lines.append("=== Channel performance (conversion) ===")
    channel_stats = (
        df.groupby("channel")["status"]
        .value_counts()
        .unstack(fill_value=0)
        .rename(columns={"lead_won": "won", "lead_lost": "lost"})
    )

    for channel, row in channel_stats.iterrows():
        won_c = row.get("won", 0)
        lost_c = row.get("lost", 0)
        total_c = won_c + lost_c
        conv_c = won_c / total_c * 100 if total_c > 0 else 0
        lines.append(f"{channel}: {conv_c:.1f}% (won={won_c}, lost={lost_c})")
    lines.append("")

    # Проблемные каналы (низкая конверсия)
    THRESHOLD = 50.0
    bad_channels = []
    for channel, row in channel_stats.iterrows():
        won_c = row.get("won", 0)
        lost_c = row.get("lost", 0)
        total_c = won_c + lost_c
        conv_c = won_c / total_c * 100 if total_c > 0 else 0
        if conv_c < THRESHOLD:
            bad_channels.append((channel, conv_c, total_c))

    lines.append(f"=== Problematic channels (conv < {THRESHOLD:.0f}%) ===")
    if not bad_channels:
        lines.append("No problematic channels by this threshold.")
    else:
        for channel, conv_c, total_c in sorted(bad_channels, key=lambda x: x[1]):
            lines.append(f"{channel}: {conv_c:.1f}% (total leads={total_c})")
    lines.append("")

    # === Best event_type x channel pairs (by conversion) ===
    lines.append("=== Best event_type x channel pairs (by conversion) ===")
    grp = df.groupby(["event_type", "channel"])["status"].value_counts().unstack(fill_value=0)
    pairs = []
    for (event_type, channel), row in grp.iterrows():
        won_c = row.get("lead_won", 0)
        lost_c = row.get("lead_lost", 0)
        total_c = won_c + lost_c
        if total_c < 5:
            continue
        conv_c = won_c / total_c * 100 if total_c > 0 else 0
        pairs.append((event_type, channel, conv_c, total_c))

    if not pairs:
        lines.append("Not enough data for pairs.")
    else:
        for event_type, channel, conv_c, total_c in sorted(
            pairs, key=lambda x: x[2], reverse=True
        )[:10]:
            lines.append(
                f"{event_type} + {channel}: {conv_c:.1f}% conv (total leads={total_c})"
            )
    lines.append("")

    # === Summary (минимальный) ===
    lines.append("=== Summary ===")
    lines.append(f"Текущая общая конверсия по лидам: {conversion_rate:.1f}%.")

    return "\n".join(lines)

if __name__ == "__main__":
    BASE_DIR = Path(__file__).parent
    DATA_PATH = BASE_DIR.parent / "data" / "events.csv"
    REPORTS_DIR = BASE_DIR.parent / "reports"
    REPORTS_DIR.mkdir(exist_ok=True)

    df = pd.read_csv(DATA_PATH)

    report_text = build_report(df)

    print(report_text)

    report_path = REPORTS_DIR / "events_report.txt"
    with report_path.open("w", encoding="utf-8") as f:
        f.write(report_text)

    print(f"Report saved to {report_path}")