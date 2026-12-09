import csv
import io
import json
import os
import subprocess
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


def query(sql):
    result = subprocess.run(
        ["psql", "-X", "-v", "ON_ERROR_STOP=1", "--csv", "-c", sql],
        check=True, capture_output=True, text=True,
    )
    return list(csv.DictReader(io.StringIO(result.stdout)))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


source = Path(os.environ["CSV_SOURCE"])
daily = defaultdict(lambda: {"count": 0, "cents": 0, "distance": Decimal(0)})
with source.open() as file:
    for row in csv.DictReader(file):
        group = daily[row["pickup_day"]]
        group["count"] += 1
        group["cents"] += int(row["amount_cents"])
        group["distance"] += Decimal(row["trip_distance"])

expected_rows = sum(group["count"] for group in daily.values())
external_rows = int(query("SELECT COUNT(*) AS rows FROM team11.team11_ext")[0]["rows"])
internal_rows = int(query("SELECT COUNT(*) AS rows FROM team11.team11_taxi")[0]["rows"])
require(expected_rows == external_rows == internal_rows, "Числа строк CSV и таблиц различаются")

segments = query("SELECT gp_segment_id, COUNT(*) AS rows FROM team11.team11_taxi GROUP BY gp_segment_id ORDER BY gp_segment_id")
require({int(row["gp_segment_id"]) for row in segments} == {0, 1}, "Данные должны присутствовать на обоих сегментах")
skew = max(int(row["rows"]) for row in segments) / min(int(row["rows"]) for row in segments)
require(skew <= 2, "Перекос распределения превышает 2")

joined_rows = int(query("SELECT COUNT(*) AS rows FROM team11.team11_taxi t JOIN public.taxi_zones z ON z.location_id=t.pickup_zone_id")[0]["rows"])
require(joined_rows == expected_rows, "JOIN потерял или размножил строки")

actual = query("SELECT * FROM team11.team11_daily ORDER BY pickup_day")
require(len(actual) == len(daily), "Неверное число строк в дневной витрине")
for row in actual:
    group = daily[row["pickup_day"]]
    revenue = Decimal(group["cents"]) / 100
    average = (group["distance"] / group["count"]).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    require(int(row["trip_count"]) == group["count"], "Неверное число поездок за день")
    require(Decimal(row["revenue"]) == revenue, "Неверная выручка за день")
    require(Decimal(row["avg_distance"]) == average, "Неверная средняя дистанция")

sizes = query("SELECT sotaidtablename AS table_name, sotaidtablesize AS table_bytes, sotaididxsize AS index_bytes FROM gp_toolkit.gp_size_of_table_and_indexes_disk WHERE sotaidschemaname='team11' AND sotaidtablename IN ('team11_taxi','team11_daily') ORDER BY sotaidtablename")
require(len(sizes) == 2, "Нет сведений о размере двух таблиц")
database_bytes = sum(int(row["table_bytes"]) + int(row["index_bytes"]) for row in sizes)
require(0 < database_bytes <= 1_000_000_000, "Размер данных вне допустимого диапазона")

report = {
    "csv_rows": expected_rows,
    "csv_bytes": source.stat().st_size,
    "external_rows": external_rows,
    "internal_rows": internal_rows,
    "segments": segments,
    "skew": skew,
    "joined_rows": joined_rows,
    "daily_rows": actual,
    "table_sizes": sizes,
    "database_bytes": database_bytes,
    "daily_matches_csv": True,
}
text = json.dumps(report, ensure_ascii=False, indent=2)
Path("reports/verification.json").write_text(text + "\n")
print(text)
print("Все проверки пройдены")
