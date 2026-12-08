"""Validation suite for Amarco Bank data warehouse, dashboard assets, and SQL."""

import csv
import glob
import json
import os
import re
import ast
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_dimension_and_fact_csvs_valid():
    csv_files = sorted(glob.glob(os.path.join(REPO_ROOT, "data", "*.csv")))
    assert len(csv_files) >= 8, "Expected core dimension and fact CSV files"
    for path in csv_files:
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            first_row = next(reader, None)
        assert header and len(header) >= 2, f"Missing header in {path}"
        assert first_row and len(first_row) == len(header), f"Malformed first row in {path}"


def test_dashboard_json_and_html():
    data_json = os.path.join(REPO_ROOT, "dashboard", "data.json")
    assert os.path.isfile(data_json)
    with open(data_json, encoding="utf-8") as f:
        payload = json.load(f)
    assert isinstance(payload, dict) and len(payload) > 0

    for html_rel in ("amarco_dashboard.html", os.path.join("dashboard", "index.html")):
        hp = os.path.join(REPO_ROOT, html_rel)
        assert os.path.isfile(hp)
        html = open(hp, encoding="utf-8", errors="replace").read().lower()
        assert "<html" in html and "</html>" in html


def test_sql_and_python_scripts_syntax():
    sql_files = sorted(glob.glob(os.path.join(REPO_ROOT, "sql", "*.sql")))
    assert len(sql_files) >= 2
    for sf in sql_files:
        txt = open(sf, encoding="utf-8", errors="replace").read()
        no_comments = re.sub(r"--[^\n]*", "", txt)
        assert no_comments.count("(") == no_comments.count(")"), f"Unbalanced parens in {sf}"
        assert re.search(r"\b(CREATE|SELECT|WITH)\b", no_comments.upper())

    for pyf in sorted(glob.glob(os.path.join(REPO_ROOT, "scripts", "*.py"))):
        src = open(pyf, encoding="utf-8", errors="replace").read()
        ast.parse(src, filename=pyf)
