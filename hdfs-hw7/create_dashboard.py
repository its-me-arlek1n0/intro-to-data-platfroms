import argparse
from decimal import Decimal
from getpass import getpass
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import json
import os
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener


TITLE = "team11_taxi_dashboard"
SCHEMA = "team11"
TABLE = "team11_daily"


class SupersetError(RuntimeError):
    pass


class CsrfField(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "csrf_token":
            self.token = attrs.get("value")
        if tag == "meta" and attrs.get("name") in {"csrf-token", "csrf_token"}:
            self.token = attrs.get("content")


class Superset:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.http = build_opener(HTTPCookieProcessor(CookieJar()))
        self.headers = {"Referer": self.base_url + "/"}

    def request(self, path, payload=None, *, form=False, method=None):
        headers = self.headers.copy()
        data = None
        if payload is not None:
            headers["Content-Type"] = (
                "application/x-www-form-urlencoded" if form else "application/json"
            )
            data = (urlencode(payload) if form else json.dumps(payload)).encode()
        request = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with self.http.open(request, timeout=30) as response:
                return response.geturl(), response.read()
        except HTTPError as error:
            try:
                message = json.load(error).get("message", error.reason)
            except ValueError:
                message = error.reason
            raise SupersetError(f"{path}: HTTP {error.code} ({message})") from None

    def login(self, username, password):
        _, body = self.request("/login/")
        parser = CsrfField()
        parser.feed(body.decode())
        if not parser.token:
            raise SupersetError("Superset did not return a login form")
        url, body = self.request("/login/", {
            "username": username, "password": password, "csrf_token": parser.token,
        }, form=True)
        if "/login" in url:
            raise SupersetError("Superset rejected the login")
        page = body.decode()
        parser = CsrfField()
        parser.feed(page)
        bootstrap = re.search(r'csrf_token.{0,30}?([A-Za-z0-9_.-]{50,})', page, re.I)
        token = parser.token or (bootstrap.group(1) if bootstrap else None)
        if not token:
            raise SupersetError("No CSRF token on the authenticated Superset page")
        self.headers["X-CSRFToken"] = token

    def api(self, path, payload=None, *, method=None):
        url, body = self.request("/api/v1/" + path, payload, method=method)
        try:
            return json.loads(body)
        except ValueError:
            raise SupersetError(f"{path}: unexpected response at {url}") from None

    def find(self, resource, field, value, **fields):
        query = urlencode({
            "q": json.dumps({"filters": [
                {"col": field, "opr": "eq", "value": value},
            ]})
        })
        results = self.api(f"{resource}/?{query}")["result"]
        matches = [
            item for item in results
            if item.get(field) == value and all(item.get(k) == v for k, v in fields.items())
        ]
        if len(matches) > 1:
            raise SupersetError(f"More than one {resource} matches {value}")
        return matches[0] if matches else None

    def team_dataset(self):
        existing = self.find("dataset", "table_name", TABLE, schema=SCHEMA)
        if existing:
            return existing["id"]
        # Доступный общий датасет указывает на подключение к Cloudberry из курса.
        public = self.find("dataset", "table_name", "taxi_small", schema="public")
        if not public:
            raise SupersetError("Cloudberry connection not found through the course dataset")
        database = self.api(f"dataset/{public['id']}")["result"]["database"]["id"]
        return self.api("dataset/", {
            "database": database, "schema": SCHEMA, "table_name": TABLE,
        })["id"]


def chart_definition(dataset, name, viz_type, column, label, daily=False):
    source = {"id": dataset, "type": "table"}
    metric = {
        "expressionType": "SIMPLE", "column": {"column_name": column},
        "aggregate": "SUM", "label": label, "hasCustomLabel": True,
        "optionName": f"sum_{column}",
    }
    form = {
        "datasource": f"{dataset}__table", "viz_type": viz_type,
        "adhoc_filters": [], "time_range": "No filter", "row_limit": 100,
    }
    query = {"metrics": [metric], "row_limit": 100}
    if daily:
        day = {
            "expressionType": "SQL", "sqlExpression": "CAST(pickup_day AS text)",
            "label": "Дата", "optionName": "pickup_day_label",
        }
        form.update({
            "x_axis": day, "metrics": [metric], "groupby": [],
            "orientation": "vertical", "show_legend": False,
            "x_axis_title": "Дата поездки", "y_axis_title": "Поездки",
            "x_axis_sort_asc": True, "y_axis_format": ",.0f",
        })
        query.update({"columns": [day], "orderby": [[day, True]]})
    else:
        form.update({
            "metric": metric, "y_axis_format": ",.2f" if column == "revenue" else ",.0f",
        })
    context = {
        "datasource": source, "queries": [query], "form_data": form,
        "result_format": "json", "result_type": "full",
    }
    return {
        "slice_name": name, "viz_type": viz_type, "datasource_type": "table",
        "datasource_id": dataset, "params": json.dumps(form),
        "query_context": json.dumps(context),
    }


def layout(charts):
    position = {
        "DASHBOARD_VERSION_KEY": "v2",
        "ROOT_ID": {"id": "ROOT_ID", "type": "ROOT", "children": ["GRID_ID"]},
        "GRID_ID": {"id": "GRID_ID", "type": "GRID", "children": ["ROW-kpi", "ROW-daily"],
                    "parents": ["ROOT_ID"]},
        "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}},
    }
    for row, entries, width, height in (
        ("ROW-kpi", charts[:2], 6, 18), ("ROW-daily", charts[2:], 12, 45),
    ):
        children = []
        for chart_id, title in entries:
            key = f"CHART-{chart_id}"
            children.append(key)
            position[key] = {
                "id": key, "type": "CHART", "children": [],
                "parents": ["ROOT_ID", "GRID_ID", row],
                "meta": {"chartId": chart_id, "width": width, "height": height,
                         "sliceName": title},
            }
        position[row] = {"id": row, "type": "ROW", "children": children,
                         "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    return position


def verify_rows(rows):
    trips = int(rows[0][0]["Поездки"])
    revenue = Decimal(str(rows[1][0]["Выручка"]))
    daily = {row["Дата"]: int(row["Поездки"]) for row in rows[2]}
    if not (
        (trips, revenue) == (100_000, Decimal("3004380.42"))
        and len(rows[2]) == len(daily) == 6 and sum(daily.values()) == trips
        and daily.get("2024-01-01") == 70_495 and daily.get("2024-01-02") == 29_491
    ):
        raise SupersetError(f"Unexpected chart data: trips={trips}, revenue={revenue}, daily={daily}")
    return trips, revenue, daily


def main():
    parser = argparse.ArgumentParser(description="Create and verify the team11 taxi dashboard")
    parser.add_argument("--url", default=os.environ.get("SUPERSET_URL", "http://127.0.0.1:18088"))
    parser.add_argument("--user", default=os.environ.get("SUPERSET_USER", "student"))
    args = parser.parse_args()
    superset = Superset(args.url)
    superset.login(args.user, os.environ.get("SUPERSET_PASSWORD") or getpass("Superset password: "))
    dataset = superset.team_dataset()
    definitions = [
        chart_definition(dataset, "team11 · Всего поездок", "big_number_total", "trip_count", "Поездки"),
        chart_definition(dataset, "team11 · Общая выручка", "big_number_total", "revenue", "Выручка"),
        chart_definition(dataset, "team11 · Поездки по дням", "echarts_timeseries_bar",
                         "trip_count", "Поездки", daily=True),
    ]
    rows = []
    for definition in definitions:
        result = superset.api("chart/data", json.loads(definition["query_context"]))["result"][0]
        rows.append(result["data"])
    trips, revenue, daily = verify_rows(rows)

    existing = superset.find("dashboard", "slug", TITLE)
    dashboard = existing["id"] if existing else superset.api("dashboard/", {
        "dashboard_title": TITLE, "slug": TITLE, "published": False,
    })["id"]
    charts = []
    for definition in definitions:
        name = definition["slice_name"]
        existing = superset.find("chart", "slice_name", name)
        definition["dashboards"] = [dashboard]
        if existing:
            chart_id = existing["id"]
            superset.api(f"chart/{chart_id}", definition, method="PUT")
        else:
            chart_id = superset.api("chart/", definition)["id"]
        charts.append((chart_id, name))
    superset.api(f"dashboard/{dashboard}", {
        "position_json": json.dumps(layout(charts), ensure_ascii=False),
        "published": True,
    }, method="PUT")
    saved = superset.api(f"dashboard/{dashboard}")["result"]
    saved_charts = superset.api(f"dashboard/{dashboard}/charts")["result"]
    if not saved.get("published") or {c["id"] for c in saved_charts} != {c[0] for c in charts}:
        raise SupersetError("Dashboard publication or chart associations could not be verified")
    persisted_rows = [
        superset.api(f"chart/{chart_id}/data/")["result"][0]["data"]
        for chart_id, _ in charts
    ]
    verify_rows(persisted_rows)
    print(json.dumps({
        "dashboard_id": dashboard, "dataset_id": dataset,
        "dashboard_path": saved.get("url") or f"/superset/dashboard/{TITLE}/",
        "charts": charts, "trips": trips, "revenue": str(revenue), "daily": daily,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
