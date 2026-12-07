"""Расписание недели для Главной хаба.

Скачивает таблицу планирования (xlsx; ID в src/home.json → weekSheet, в репозиторий не идёт),
берёт самую свежую вкладку «Планирование ДД.ММ», строку «Диана» (8 часовых слотов × ПН–ПТ)
и пишет src/week.json. Если таблица недоступна, оставляет прошлый src/week.json и выходит с кодом 2.

Запуск: python -I tools/week.py [путь-к-xlsx]   (без аргумента качает из Google)
Вызывается из build.mjs.
"""
import datetime as dt
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

import openpyxl

WHO = "Диана"
DAYS = ["ПН", "ВТ", "СР", "ЧТ", "ПТ"]
SRC = Path(__file__).resolve().parent.parent / "src"
OUT = SRC / "week.json"


def sheet_date(title, today):
    """«Планирование 07.12» → дата понедельника; год подбирается ближайший к сегодня."""
    m = re.search(r"Планирование\s+(\d{1,2})\.(\d{1,2})", title)
    if not m:
        return None
    d, mo = int(m.group(1)), int(m.group(2))
    cands = []
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            cands.append(dt.date(y, mo, d))
        except ValueError:
            pass
    return min(cands, key=lambda x: abs((x - today).days)) if cands else None


def cell(v):
    s = str(v).strip() if v is not None else ""
    return "" if s in ("", "-", "—", "–") else s


def parse(wb, today):
    sheets = [(sheet_date(ws.title, today), ws) for ws in wb.worksheets]
    sheets = [x for x in sheets if x[0]]
    if not sheets:
        raise ValueError("нет вкладок «Планирование ДД.ММ»")
    monday, ws = max(sheets, key=lambda x: x[0])

    rows = list(ws.iter_rows())
    start = next((i for i, r in enumerate(rows) if str(r[0].value or "").strip().startswith(WHO)), None)
    if start is None:
        raise ValueError(f"на вкладке «{ws.title}» нет строки «{WHO}»")

    # шапка с днями: ближайшая строка выше, где есть «ПН»
    head = next(i for i in range(start - 1, -1, -1) if any(str(c.value or "").strip() == "ПН" for c in rows[i]))
    cols = {}
    for c in rows[head]:
        name = str(c.value or "").strip()
        if name in DAYS and name not in cols:
            cols[name] = c.column - 1

    # слоты: строки, объединённые с ячейкой имени (A2:A9), иначе 8 строк
    end = start + 7
    for rng in ws.merged_cells.ranges:
        if rng.min_col == 1 and rng.min_row == start + 1:
            end = rng.max_row - 1
    slots = rows[start:end + 1]

    days = []
    for n, name in enumerate(DAYS):
        blocks = []
        for r in slots:
            ci = cols.get(name)
            p = cell(r[ci].value) if ci is not None and ci < len(r) else ""
            p = p or None
            if blocks and blocks[-1]["p"] == p:
                blocks[-1]["h"] += 1
            else:
                blocks.append({"p": p, "h": 1})
        days.append({"wd": name, "date": (monday + dt.timedelta(days=n)).isoformat(), "blocks": blocks})
    return {"sheet": ws.title, "monday": monday.isoformat(), "days": days}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    today = dt.date.today()
    try:
        sheet_id = json.loads((SRC / "home.json").read_text(encoding="utf-8"))["weekSheet"]
        if len(sys.argv) > 1:
            data = Path(sys.argv[1]).read_bytes()
        else:
            req = urllib.request.Request(f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx")
            data = urllib.request.urlopen(req, timeout=30).read()
        week = parse(openpyxl.load_workbook(io.BytesIO(data)), today)
        week["url"] = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
    except Exception as e:  # noqa: BLE001 — любая беда с таблицей: оставить прошлую неделю
        print(f"неделя: не обновлена ({e}); остаётся прошлое расписание", file=sys.stderr)
        sys.exit(2)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(week, ensure_ascii=False, indent=2), encoding="utf-8")
    print("неделя:", week["sheet"], "·", " ".join(f"{d['wd']} {sum(b['h'] for b in d['blocks'] if b['p'])}ч" for d in week["days"]))


if __name__ == "__main__":
    main()
