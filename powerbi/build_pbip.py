"""Sinh powerbi/olist_dw.pbip (semantic model TMDL + report PBIR) từ schema bi và powerbi/measures.dax.

Chạy: make pbip  (cần Postgres đang chạy và make build đã tạo schema bi).
Máy ảo trên Mac: PBI_SERVER=<IP của Mac>:5432 make pbip.
Bản offline (không cần kết nối Postgres): make pbip-offline → powerbi/dist/olist_dw_offline.zip, gồm
file .pbip + thư mục data/ chứa CSV chụp từ schema bi. Giải nén vào C:\olist (hoặc sửa tham số DataFolder).
Bố cục trang theo powerbi/dashboard_spec.md. Sửa trong Power BI Desktop rồi lưu đè cũng được; chạy lại script
sẽ ghi đè các thay đổi đó.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import uuid
from pathlib import Path

from ml.common.db import read_sql

ROOT = Path(__file__).resolve().parent
NAME = "olist_dw"
OFFLINE = "--offline" in sys.argv
OUT = ROOT / "dist" / "offline" if OFFLINE else ROOT
SM = OUT / f"{NAME}.SemanticModel"
RP = OUT / f"{NAME}.Report"
DATA_FOLDER = os.environ.get("PBI_DATA_FOLDER", r"C:\olist\data")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
# Máy ảo Windows trên Mac: PBI_SERVER=<IP của Mac>:5432 make pbip (hoặc sửa tham số Server trong Desktop)
SERVER = os.environ.get("PBI_SERVER", "localhost:5432")
NS = uuid.UUID("6f1c2b8e-0d3a-4c1e-9a55-0b7d2f1e9c01")

# ----------------------------------------------------------------------------- semantic model

TABLES = [
    "v_dim_date", "v_dim_state", "v_dim_customer_geo", "v_dim_order_status", "v_dim_category",
    "v_fact_fulfillment", "v_fact_review", "v_fact_geo_month", "v_fact_category_month",
    "v_order_late_risk", "v_late_risk_drivers", "v_hub_scenario", "v_hub_location", "v_courier_plan",
    "v_area_forecast", "v_area_segment", "v_area_opportunity",
    "v_category_forecast", "v_category_opportunity",
    "v_recommendations", "v_dq_results", "v_etl_run_log", "v_model_registry",
]

# (from table, from column, to table, to column, one-to-one both directions?)
RELATIONSHIPS = [
    ("v_fact_fulfillment", "purchase_date_key", "v_dim_date", "date_key", False),
    ("v_fact_review", "review_creation_date_key", "v_dim_date", "date_key", False),
    ("v_fact_geo_month", "month_date_key", "v_dim_date", "date_key", False),
    ("v_fact_category_month", "month_date_key", "v_dim_date", "date_key", False),
    ("v_fact_fulfillment", "customer_geo_key", "v_dim_customer_geo", "geo_key", False),
    ("v_fact_geo_month", "geo_key", "v_dim_customer_geo", "geo_key", False),
    ("v_dim_customer_geo", "state_code", "v_dim_state", "state_code", False),
    ("v_fact_category_month", "customer_state_code", "v_dim_state", "state_code", False),
    ("v_area_segment", "state_code", "v_dim_state", "state_code", True),
    ("v_area_opportunity", "state_code", "v_dim_state", "state_code", False),
    ("v_area_forecast", "state_code", "v_dim_state", "state_code", False),
    ("v_courier_plan", "State Code", "v_dim_state", "state_code", False),
    ("v_fact_fulfillment", "order_status_key", "v_dim_order_status", "order_status_key", False),
    ("v_order_late_risk", "Order ID", "v_fact_fulfillment", "Order ID", False),
    ("v_hub_location", "Scenario ID", "v_hub_scenario", "Scenario ID", False),
    ("v_fact_category_month", "category_key", "v_dim_category", "category_key", False),
    ("v_category_opportunity", "category_key", "v_dim_category", "category_key", False),
    ("v_category_forecast", "category_key", "v_dim_category", "category_key", False),
]

SORT_BY = {
    ("v_dim_date", "Year Month"): "Year Month Sort",
    ("v_dim_date", "Month Name"): "Month No",
    ("v_dim_date", "Month Short"): "Month No",
    ("v_dim_date", "Day Name"): "Day Of Week No",
}

TYPE_MAP = {
    "integer": "int64", "bigint": "int64", "smallint": "int64",
    "numeric": "double", "double precision": "double", "real": "double",
    "text": "string", "character varying": "string",
    "date": "dateTime", "timestamp with time zone": "dateTime", "timestamp without time zone": "dateTime",
    "boolean": "boolean",
}
M_TYPE = {"int64": "Int64.Type", "double": "type number", "string": "type text",
          "dateTime": "type datetime", "boolean": "type logical"}
WHAT_IF = {"W Growth": 0.30, "W Size": 0.30, "W Supply Gap": 0.25, "W On-time": 0.15}


def q(name: str) -> str:
    """Tên trong TMDL: thêm nháy đơn khi có ký tự đặc biệt."""
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


def is_hidden(col: str) -> bool:
    return col.endswith("_key") or col.endswith("run_id") or col in {"ibge_state_id", "log_id"}


def bi_columns() -> dict[str, list[tuple[str, str]]]:
    df = read_sql(
        """
        select table_name, column_name, data_type
        from information_schema.columns
        where table_schema = 'bi'
        order by table_name, ordinal_position
        """
    )
    out: dict[str, list[tuple[str, str]]] = {}
    for r in df.itertuples():
        if r.data_type in TYPE_MAP:  # bỏ uuid, jsonb
            out.setdefault(r.table_name, []).append((r.column_name, TYPE_MAP[r.data_type]))
    return out


def table_tmdl(table: str, cols: list[tuple[str, str]]) -> str:
    lines = [f"table {q(table)}"]
    if table == "v_dim_date":
        lines.append("\tdataCategory: Time")
    lines.append("")
    for col, dtype in cols:
        lines.append(f"\tcolumn {q(col)}")
        lines.append(f"\t\tdataType: {dtype}")
        if table == "v_dim_date" and col == "Date":
            lines.append("\t\tisKey")
            lines.append("\t\tformatString: yyyy-mm-dd")
        elif dtype == "dateTime":
            lines.append("\t\tformatString: yyyy-mm-dd")
        if is_hidden(col):
            lines.append("\t\tisHidden")
        lines.append("\t\tsummarizeBy: none")
        lines.append(f"\t\tsourceColumn: {col}")
        if (table, col) in SORT_BY:
            lines.append(f"\t\tsortByColumn: {q(SORT_BY[(table, col)])}")
        lines.append("")
    names = ", ".join(json.dumps(c) for c, _ in cols)
    if OFFLINE:
        types = ", ".join(f"{{{json.dumps(c)}, {M_TYPE[t]}}}" for c, t in cols)
        body = [
            f'Csv.Document(File.Contents(DataFolder & "\\{table}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
            f'Selected = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")',
        ]
    else:
        body = [
            "PostgreSQL.Database(Server, Database),",
            f'View = Source{{[Schema="bi",Item="{table}"]}}[Data],',
            f"Selected = Table.SelectColumns(View, {{{names}}})",
        ]
    lines += [
        f"\tpartition {q(table)} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = " + body[0],
        *[f"\t\t\t\t    {b}" for b in body[1:]],
        "\t\t\t\tin",
        "\t\t\t\t    Selected",
        "",
    ]
    return "\n".join(lines)


FOLDER_RE = re.compile(r"Folder:\s*(\d \S.*)$")
MEASURE_START = re.compile(r"^(?!VAR |RETURN)([A-Z][A-Za-z0-9 %&'\-]*?(?: \([^)]*\))?) =\s*(.*)$")


def parse_measures(path: Path) -> list[dict]:
    """Đọc measures.dax: khối 'Tên = biểu thức' cách nhau bằng dòng trống; bỏ mục 0 (bảng what-if)."""
    measures, folder, cur = [], None, None
    for raw in path.read_text().splitlines():
        line = raw.rstrip()
        m = FOLDER_RE.search(line)
        if line.startswith("//") and m:
            folder = m.group(1).strip()
            continue
        if folder is None:
            continue
        if not line.strip():
            cur = None
            continue
        if line.startswith("//"):
            continue
        start = MEASURE_START.match(line)
        if start:
            cur = {"name": start.group(1).strip(), "lines": [start.group(2)] if start.group(2) else [], "folder": folder}
            measures.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return measures


FORMATS = {"AOV": "#,##0.00", "Hub Demand Within 300km": "0.0%", "Last Pipeline Run": "yyyy-mm-dd hh:nn"}


def fmt(name: str) -> str:
    if name in FORMATS:
        return FORMATS[name]
    n = name.lower()
    if any(k in n for k in ["rate", "share", "%"]):
        return "0.0%"
    if "score" in n and "opportunity" not in n:
        return "0.00"
    if "opportunity score" in n or n.endswith(" value") or n in {"hub lat", "hub lng", "driver importance"}:
        return "0.000"
    if any(k in n for k in ["gmv", "aov", "forecast", "actual"]) and "orders" not in n:
        return "#,##0"
    if "days" in n or "km" in n:
        return "0.0"
    return "#,##0"


def measures_tmdl(measures: list[dict]) -> str:
    lines = ["table _Measures", ""]
    for m in measures:
        expr = [l for l in m["lines"] if l.strip()]
        if len(expr) == 1:
            lines.append(f"\tmeasure {q(m['name'])} = {expr[0].strip()}")
        else:
            lines.append(f"\tmeasure {q(m['name'])} =")
            lines += [f"\t\t\t{l}" for l in expr]
        lines.append(f"\t\tformatString: {fmt(m['name'])}")
        lines.append(f"\t\tdisplayFolder: {m['folder']}")
        lines.append("")
    lines += [
        "\tcolumn Column",
        "\t\tdataType: string",
        "\t\tisHidden",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: Column",
        "",
        "\tpartition _Measures = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = #table(type table [Column = text], {})",
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
    ]
    return "\n".join(lines)


def what_if_tmdl(name: str) -> str:
    return "\n".join([
        f"table {q(name)}",
        "",
        "\tcolumn Value",
        "\t\tdataType: double",
        "\t\tisNameInferred",
        "\t\tformatString: 0.00",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [Value]",
        "",
        f"\tpartition {q(name)} = calculated",
        "\t\tmode: import",
        "\t\tsource = GENERATESERIES ( 0, 1, 0.05 )",
        "",
    ])


def write_semantic_model(measures: list[dict]) -> None:
    cols = bi_columns()
    missing = [t for t in TABLES if t not in cols]
    if missing:
        raise SystemExit(f"Thiếu view trong schema bi: {missing} (chạy make build trước)")
    d = SM / "definition"
    (d / "tables").mkdir(parents=True)
    (SM / "definition.pbism").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "settings": {},
    }, indent=2) + "\n")
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1601\n\n")
    (d / "model.tmdl").write_text("\n".join([
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "\tannotation __PBI_TimeIntelligenceEnabled = 0",
        "",
    ]))
    params = [
        f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        "",
    ] if OFFLINE else [
        f'expression Server = "{SERVER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        "",
        'expression Database = "olist_dw" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        "",
    ]
    (d / "expressions.tmdl").write_text("\n".join(params))
    if OFFLINE:
        export_csv(cols)
    for t in TABLES:
        (d / "tables" / f"{t}.tmdl").write_text(table_tmdl(t, cols[t]))
    (d / "tables" / "_Measures.tmdl").write_text(measures_tmdl(measures))
    for name in WHAT_IF:
        (d / "tables" / f"{name}.tmdl").write_text(what_if_tmdl(name))
    rel = []
    for ft, fc, tt, tc, one in RELATIONSHIPS:
        rel.append(f"relationship {uuid.uuid5(NS, f'{ft}.{fc}->{tt}.{tc}')}")
        if one:
            rel.append("\tfromCardinality: one")
            rel.append("\tcrossFilteringBehavior: bothDirections")
        rel.append(f"\tfromColumn: {q(ft)}.{q(fc)}")
        rel.append(f"\ttoColumn: {q(tt)}.{q(tc)}")
        rel.append("")
    (d / "relationships.tmdl").write_text("\n".join(rel))


def export_csv(cols: dict[str, list[tuple[str, str]]]) -> None:
    """Chụp các view bi ra CSV (UTF-8, ngày ISO, số dấu chấm, bool true/false) cho bản offline."""
    out = OUT / "data"
    out.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        select = ", ".join(
            f"{json.dumps(c)}::timestamp as {json.dumps(c)}" if dt == "dateTime" else json.dumps(c)
            for c, dt in cols[t]
        )
        df = read_sql(f"select {select} from bi.{t}")
        for c, dt in cols[t]:
            if dt == "int64":
                df[c] = df[c].astype("Int64")
            elif dt == "boolean":
                df[c] = df[c].map({True: "true", False: "false"})
            elif dt == "dateTime":
                df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
        df.to_csv(out / f"{t}.csv", index=False, encoding="utf-8")


# ----------------------------------------------------------------------------- report helpers

def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    elif v is None:
        s = "null"
    elif isinstance(v, str) and v.startswith("datetime'"):
        s = v
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"Literal": {"Value": s}}


def M(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def C(table: str, col: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def ref(field: dict) -> tuple[str, str]:
    k = next(iter(field))
    return field[k]["Expression"]["SourceRef"]["Entity"], field[k]["Property"]


def proj(field: dict) -> dict:
    ent, prop = ref(field)
    return {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}


def src_col(alias: str, col: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": col}}


def filt_in(table: str, col: str, values: list, name: str) -> dict:
    return {
        "name": name,
        "field": C(table, col),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [src_col("t", col)], "Values": [[lit(v)] for v in values]}}}],
        },
    }


def filt_not_blank(table: str, col: str, name: str) -> dict:
    return {
        "name": name,
        "field": C(table, col),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"Not": {"Expression": {"Comparison": {
                "ComparisonKind": 0, "Left": src_col("t", col), "Right": lit(None)}}}}}],
        },
    }


def filt_top(table: str, col: str, measure: str, n: int, name: str) -> dict:
    return {
        "name": name,
        "field": C(table, col),
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                    "Version": 2,
                    "From": [{"Name": "t", "Entity": table, "Type": 0}, {"Name": "m", "Entity": "_Measures", "Type": 0}],
                    "Select": [{**src_col("t", col), "Name": "field"}],
                    "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                        "Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}}}],
                    "Top": n,
                }}}, "Type": 2},
                {"Name": "t", "Entity": table, "Type": 0},
            ],
            "Where": [{"Condition": {"In": {"Expressions": [src_col("t", col)],
                                            "Table": {"SourceRef": {"Source": "subquery"}}}}}],
        },
    }


def prop_lit(v) -> dict:
    return {"expr": lit(v)}


class Page:
    def __init__(self, name: str, display: str, question: str):
        self.name, self.display, self.question = name, display, question
        self.visuals: list[dict] = []
        self.filters: list[dict] = []
        self.no_filter: list[tuple[str, str]] = []
        self.n = 0
        self.text(question, 20, 10, 590, 50, size="18pt", bold=True)

    def _add(self, visual: dict, x, y, w, h, filters=None) -> str:
        self.n += 1
        name = f"{self.name}_v{self.n:02d}"
        vc = {
            "$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.0.0/schema.json",
            "name": name,
            "position": {"x": x, "y": y, "z": self.n * 1000, "width": w, "height": h, "tabOrder": self.n * 1000},
            "visual": visual,
        }
        if filters:
            vc["filterConfig"] = {"filters": filters}
        self.visuals.append(vc)
        return name

    @staticmethod
    def _title(text: str | None) -> dict:
        if not text:
            return {}
        return {"visualContainerObjects": {"title": [{"properties": {
            "show": prop_lit(True), "text": prop_lit(text)}}]}}

    def text(self, value, x, y, w, h, size="11pt", bold=False):
        style = {"fontSize": size}
        if bold:
            style["fontWeight"] = "bold"
        return self._add({"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": [{"value": value, "textStyle": style}]}]}}]}}, x, y, w, h)

    def chart(self, vtype, roles: dict, x, y, w, h, title=None, sort=None, filters=None, objects=None):
        visual = {"visualType": vtype, "query": {"queryState": {
            role: {"projections": [proj(f) for f in fields]} for role, fields in roles.items() if fields}}}
        if sort:
            field, direction = sort
            visual["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}], "isDefaultSort": False}
        if objects:
            visual["objects"] = objects
        visual.update(self._title(title))
        return self._add(visual, x, y, w, h, filters)

    def cards(self, measures: list[str], y=70, h=90):
        w = (1240 - 10 * (len(measures) - 1)) / len(measures)
        for i, m in enumerate(measures):
            self.chart("card", {"Values": [M(m)]}, round(20 + i * (w + 10)), y, round(w), h)

    def slicer(self, field, x, y, w=200, h=56, title=None, default=None, single=False, sync=False):
        objects = {"data": [{"properties": {"mode": prop_lit("Dropdown")}}]}
        if single:
            objects["selection"] = [{"properties": {"singleSelect": prop_lit(True)}}]
        if default is not None:
            ent, col = ref(field)
            objects["general"] = [{"properties": {"filter": {"filter": {
                "Version": 2,
                "From": [{"Name": "t", "Entity": ent, "Type": 0}],
                "Where": [{"Condition": {"In": {"Expressions": [src_col("t", col)], "Values": [[lit(default)]]}}}],
            }}}}]
        name = self.chart("slicer", {"Values": [field]}, x, y, w, h, title=title, objects=objects)
        if sync:
            ent, col = ref(field)
            self.visuals[-1]["visual"]["syncGroup"] = {"groupName": f"{ent}.{col}", "fieldChanges": True,
                                                       "filterChanges": True}
        return name

    def write(self, pages_dir: Path) -> None:
        d = pages_dir / self.name
        page = {
            "$schema": f"{SCHEMA}/item/report/definition/page/2.0.0/schema.json",
            "name": self.name,
            "displayName": self.display,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        }
        if self.filters:
            page["filterConfig"] = {"filters": self.filters}
        if self.no_filter:
            page["visualInteractions"] = [{"source": s, "target": t, "type": "NoFilter"} for s, t in self.no_filter]
        (d / "visuals").mkdir(parents=True)
        (d / "page.json").write_text(json.dumps(page, indent=2, ensure_ascii=False) + "\n")
        for v in self.visuals:
            vd = d / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------- pages (dashboard_spec.md mục 3)

def pages() -> list[Page]:
    ym = C("v_dim_date", "Year Month")
    region = C("v_dim_state", "region_name")
    state = C("v_dim_state", "state_code")
    out = []

    p = Page("p1_exec", "1 Executive", "How is the marketplace doing?")
    p.slicer(ym, 840, 10, title="Month", sync=True)
    p.slicer(region, 1060, 10, title="Region", sync=True)
    p.cards(["GMV", "Orders", "AOV", "Late Rate", "Avg Review Score"])
    p.chart("lineClusteredColumnComboChart", {"Category": [ym], "Y": [M("GMV")], "Y2": [M("Orders")]},
            20, 170, 760, 270, title="GMV and orders by month")
    p.chart("clusteredBarChart", {"Category": [C("v_dim_state", "state_name")], "Y": [M("Late Rate")]},
            800, 170, 460, 540, title="Late rate by state", sort=(M("Late Rate"), "Descending"))
    p.chart("clusteredColumnChart", {"Category": [region], "Y": [M("GMV")]},
            20, 450, 370, 260, title="GMV by region", sort=(M("GMV"), "Descending"))
    p.chart("clusteredBarChart", {"Category": [C("v_recommendations", "decision_maker")], "Y": [M("Recommendations")]},
            410, 450, 370, 260, title="Recommendations by decision maker")
    out.append(p)

    p = Page("p2_logistics", "2 P1 Logistics", "Where are orders late, and why?")
    p.slicer(ym, 840, 10, title="Month", sync=True)
    p.slicer(region, 1060, 10, title="Region", sync=True)
    p.cards(["Late Orders", "Late Rate", "Transit Share", "Score On-time Orders", "Score Late Orders"])
    p.chart("scatterChart", {"Category": [state], "X": [M("Orders")], "Y": [M("Late Rate")], "Size": [M("Late Orders")]},
            20, 170, 620, 300, title="Orders vs late rate by state (bubble = late orders)")
    p.chart("lineChart", {"Category": [ym], "Y": [M("Late Rate")]}, 660, 170, 600, 300, title="Late rate by month")
    p.chart("clusteredColumnChart", {"Category": [state], "Y": [M("Avg Dispatch Days"), M("Avg Transit Days")]},
            20, 480, 1240, 230, title="Days with the seller vs with the carrier, by state",
            sort=(M("Avg Transit Days"), "Descending"))
    out.append(p)

    p = Page("p3_logistics_plan", "3 P1 Hubs & Couriers", "Where should we add hubs and couriers?")
    k = p.slicer(C("v_hub_scenario", "Hub Count (k)"), 620, 10, w=200, title="Number of hubs", default=5, single=True)
    p.slicer(C("v_hub_scenario", "Weight Basis"), 840, 10, title="Weight", default="delivered_orders", single=True)
    p.slicer(C("v_hub_scenario", "Method"), 1060, 10, title="Method", default="p_median_milp", single=True)
    p.cards(["Hub Avg Distance km", "Hub Demand Within 300km", "Hub Predicted Late Rate", "High Risk Orders"])
    p.chart("scatterChart", {"Category": [C("v_hub_location", "Geo Cell ID")], "Series": [C("v_hub_location", "State Code")],
                             "X": [M("Hub Lng")], "Y": [M("Hub Lat")], "Size": [M("Hub Assigned Orders")]},
            20, 170, 420, 300, title="Hub locations (longitude, latitude)")
    line = p.chart("lineChart", {"Category": [C("v_hub_scenario", "Hub Count (k)")], "Y": [M("Hub Demand Within 300km")]},
                   460, 170, 380, 300, title="Demand within 300 km by number of hubs")
    p.no_filter.append((k, line))
    p.chart("clusteredBarChart", {"Category": [C("v_late_risk_drivers", "Feature")], "Y": [M("Driver Importance")]},
            860, 170, 400, 300, title="What drives late-delivery risk",
            sort=(M("Driver Importance"), "Descending"),
            filters=[filt_top("v_late_risk_drivers", "Feature", "Driver Importance", 8, "f_top_drivers")])
    p.chart("tableEx", {"Values": [C("v_courier_plan", "Priority Rank"), C("v_courier_plan", "State Code"),
                                   C("v_courier_plan", "Forecast Late Orders"), C("v_courier_plan", "Current Late Rate"),
                                   C("v_courier_plan", "Recommended Focus")]},
            20, 480, 760, 230, title="Courier plan, September 2018",
            sort=(C("v_courier_plan", "Priority Rank"), "Ascending"),
            filters=[filt_in("v_courier_plan", "Forecast Month", ["datetime'2018-09-01T00:00:00'"], "f_month")])
    p.chart("tableEx", {"Values": [C("v_recommendations", "subject_id"), C("v_recommendations", "action"),
                                   C("v_recommendations", "rationale")]},
            800, 480, 460, 230, title="Recommendations",
            filters=[filt_in("v_recommendations", "decision_maker", ["logistics"], "f_dm")])
    out.append(p)

    p = Page("p4_regional", "4 P2 Regional", "Which markets are large but served from other states?")
    p.slicer(ym, 840, 10, title="Month", sync=True)
    p.slicer(region, 1060, 10, title="Region", sync=True)
    p.cards(["Market GMV", "New Customers", "Local Share", "Orders per 1000"])
    p.chart("clusteredBarChart", {"Category": [state], "Y": [M("Supply Gap Share")]},
            20, 170, 400, 540, title="Share of GMV bought from other states",
            sort=(M("Supply Gap Share"), "Descending"))
    p.chart("scatterChart", {"Category": [state], "Series": [C("v_area_segment", "segment")],
                             "X": [M("Market GMV")], "Y": [M("Local Share")], "Size": [M("Market Orders")]},
            440, 170, 820, 300, title="Market size vs local sellers, by segment")
    p.chart("tableEx", {"Values": [state, C("v_area_segment", "segment"), M("Market GMV"), M("Orders per 1000"),
                                   M("Local Share"), M("Market Late Rate")]},
            440, 480, 820, 230, title="States", sort=(M("Market GMV"), "Descending"))
    out.append(p)

    p = Page("p5_expansion", "5 P2 Expansion", "Which states should we expand in first?")
    p.text("Weights (default 0.30 / 0.30 / 0.25 / 0.15)", 20, 62, 400, 24)
    for i, name in enumerate(WHAT_IF):
        p.slicer(C(name, "Value"), 20 + i * 190, 86, w=180, title=name.replace("W ", "Weight: "), single=True)
    rank = p.chart("tableEx", {"Values": [C("v_area_opportunity", "state_code"), C("v_area_opportunity", "segment"),
                                          M("Opportunity Score (What-if)"), M("Opportunity Rank (What-if)"),
                                          M("Rank Change vs ML"), C("v_area_opportunity", "recommended_action"),
                                          C("v_area_opportunity", "top_drivers")]},
                   20, 150, 760, 560, title="Opportunity ranking",
                   sort=(M("Opportunity Score (What-if)"), "Descending"),
                   filters=[filt_in("v_area_opportunity", "low_volume_flag", [0], "f_lowvol")])
    st = p.slicer(state, 800, 86, w=460, title="State for the forecast (empty = all states)")
    p.no_filter.append((st, rank))
    p.chart("lineChart", {"Category": [C("v_area_forecast", "month")],
                          "Y": [M("Area Actual"), M("Area Forecast"), M("Area Forecast Low"), M("Area Forecast High")]},
            800, 150, 460, 290, title="GMV: test months and 3-month forecast",
            filters=[filt_in("v_area_forecast", "metric", ["gmv"], "f_metric"),
                     filt_in("v_area_forecast", "geo_level", ["state"], "f_level")])
    p.chart("tableEx", {"Values": [C("v_recommendations", "subject_id"), C("v_recommendations", "action"),
                                   C("v_recommendations", "rationale")]},
            800, 450, 460, 260, title="Recommendations",
            filters=[filt_in("v_recommendations", "decision_maker", ["expansion"], "f_dm")])
    out.append(p)

    p = Page("p6_category", "6 P3 Category", "Which categories sell well, and which have quality problems?")
    p.slicer(ym, 840, 10, title="Month", sync=True)
    p.slicer(C("v_dim_category", "category_group"), 1060, 10, title="Category group")
    p.cards(["Cat GMV", "Cat Avg Score", "Cat Low Score Rate", "Cat Late Rate", "Cat Freight Ratio"])
    p.chart("clusteredBarChart", {"Category": [C("v_dim_category", "category_name")], "Y": [M("Cat GMV")]},
            20, 170, 500, 540, title="Top 15 categories by GMV", sort=(M("Cat GMV"), "Descending"),
            filters=[filt_top("v_dim_category", "category_name", "Cat GMV", 15, "f_top15")])
    p.chart("scatterChart", {"Category": [C("v_dim_category", "category_name")],
                             "X": [M("Cat GMV Share")], "Y": [M("Cat Avg Score")], "Size": [M("Cat Orders")]},
            540, 170, 720, 300, title="GMV share vs review score")
    p.chart("lineChart", {"Category": [ym], "Y": [M("Cat GMV")], "Series": [C("v_dim_category", "category_group")]},
            540, 480, 720, 230, title="GMV by month and category group")
    out.append(p)

    p = Page("p7_portfolio", "7 P3 Portfolio", "Which categories should we grow, and which should we fix?")
    p.slicer(C("v_category_opportunity", "portfolio_class"), 620, 10, title="Portfolio class")
    fg = p.slicer(C("v_category_forecast", "category_group"), 840, 10, w=420, title="Group for the forecast (empty = all)")
    p.cards(["Categories Grow", "Categories Quality Flag"], h=80)
    scatter = p.chart("scatterChart", {"Category": [C("v_category_opportunity", "category_code")],
                                       "Series": [C("v_category_opportunity", "portfolio_class")],
                                       "X": [M("Opp GMV Share")], "Y": [M("Opp Relative Growth")],
                                       "Size": [M("Opp GMV 12m")]},
                      20, 160, 620, 310, title="Growth–share matrix (growth relative to the platform)",
                      filters=[filt_not_blank("v_category_opportunity", "portfolio_class", "f_class")])
    p.no_filter.append((fg, scatter))
    p.chart("lineChart", {"Category": [C("v_category_forecast", "month")],
                          "Y": [M("Cat Actual"), M("Cat Forecast"), M("Cat Forecast Low"), M("Cat Forecast High")]},
            660, 160, 600, 310, title="GMV: test months and 3-month forecast",
            filters=[filt_in("v_category_forecast", "metric", ["gmv"], "f_metric"),
                     filt_in("v_category_forecast", "category_level", ["group"], "f_level")])
    p.chart("tableEx", {"Values": [C("v_category_opportunity", "rank"), C("v_category_opportunity", "category_code"),
                                   C("v_category_opportunity", "portfolio_class"),
                                   C("v_category_opportunity", "opportunity_score"),
                                   C("v_category_opportunity", "quality_flag"),
                                   C("v_category_opportunity", "recruit_sellers_flag"),
                                   C("v_category_opportunity", "recommended_action")]},
            20, 480, 1240, 230, title="Category ranking",
            sort=(C("v_category_opportunity", "rank"), "Ascending"),
            filters=[filt_in("v_category_opportunity", "low_volume_flag", [0], "f_lowvol")])
    out.append(p)

    p = Page("p8_quality", "8 Data Quality", "How far can we trust these numbers?")
    p.cards(["Test Pass Rate", "Tests Total", "DQ Issue Share", "Failed Steps", "Last Pipeline Run"])
    p.chart("clusteredColumnChart", {"Category": [C("v_dq_results", "test_type")], "Y": [M("Tests Total")],
                                     "Series": [C("v_dq_results", "status")]},
            20, 170, 400, 300, title="dbt tests in the last build")
    p.chart("tableEx", {"Values": [C("v_fact_fulfillment", "DQ Issue"), M("Order Rows")]},
            440, 170, 400, 300, title="Orders with inconsistent timestamps",
            sort=(M("Order Rows"), "Descending"),
            filters=[filt_not_blank("v_fact_fulfillment", "DQ Issue", "f_issue")])
    p.chart("tableEx", {"Values": [C("v_model_registry", "model_name"), C("v_model_registry", "model_version"),
                                   C("v_model_registry", "trained_at"), C("v_model_registry", "train_window")]},
            860, 170, 400, 300, title="Latest model runs")
    p.chart("tableEx", {"Values": [C("v_etl_run_log", "started_at"), C("v_etl_run_log", "step"),
                                   C("v_etl_run_log", "status"), C("v_etl_run_log", "duration_s"),
                                   C("v_etl_run_log", "rows_out")]},
            20, 480, 1240, 230, title="Pipeline log", sort=(C("v_etl_run_log", "started_at"), "Descending"))
    out.append(p)
    return out


THEME = {
    "name": "Olist DSS",
    "dataColors": ["#1F6FB2", "#F28E2B", "#59A14F", "#C0392B", "#76B7B2", "#EDC948", "#B07AA1", "#9C755F"],
    "background": "#FFFFFF",
    "foreground": "#252423",
    "tableAccent": "#1F6FB2",
    "good": "#59A14F",
    "bad": "#C0392B",
}


def write_report() -> None:
    d = RP / "definition"
    res = RP / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True)
    (res / "OlistTheme.json").write_text(json.dumps(THEME, indent=2) + "\n")
    (RP / "definition.pbir").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}},
    }, indent=2) + "\n")
    (d / "pages").mkdir(parents=True)
    (d / "version.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    }, indent=2) + "\n")
    window = filt_in("v_dim_date", "In Analysis Window", [True], "f_window")
    (d / "report.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {"customTheme": {
            "name": "OlistTheme.json",
            "reportVersionAtImport": {"visual": "2.0.0", "page": "2.0.0", "report": "3.0.0"},
            "type": "RegisteredResources",
        }},
        "filterConfig": {"filters": [window]},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [
            {"name": "OlistTheme.json", "path": "OlistTheme.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized"},
    }, indent=2) + "\n")
    ps = pages()
    for p in ps:
        p.write(d / "pages")
    (d / "pages" / "pages.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.name for p in ps],
        "activePageName": ps[0].name,
    }, indent=2) + "\n")


def main() -> None:
    for path in (SM, RP, OUT / "data"):
        if path.exists():
            shutil.rmtree(path)
    measures = parse_measures(ROOT / "measures.dax")
    write_semantic_model(measures)
    write_report()
    (OUT / f"{NAME}.pbip").write_text(json.dumps({
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }, indent=2) + "\n")
    print(f"{NAME}.pbip: {len(TABLES)} view, {len(measures)} measure, {len(RELATIONSHIPS)} relationship, {len(pages())} trang")
    if OFFLINE:
        zip_path = shutil.make_archive(str(ROOT / "dist" / f"{NAME}_offline"), "zip", OUT)
        print(f"Bản offline: {zip_path} (giải nén vào {DATA_FOLDER.rsplit(chr(92), 1)[0]})")


if __name__ == "__main__":
    main()
