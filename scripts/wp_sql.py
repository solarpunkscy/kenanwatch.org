"""Read All-in-One WP Migration SQL dumps."""

from __future__ import annotations

import re
from pathlib import Path


def parse_sql_values(payload: str) -> list[list[str | None]]:
    rows: list[list[str | None]] = []
    i = 0
    n = len(payload)
    while i < n:
        while i < n and payload[i] in " \n\r\t,;":
            i += 1
        if i >= n or payload[i] != "(":
            break
        i += 1
        row: list[str | None] = []
        while True:
            while i < n and payload[i] in " \n\r\t":
                i += 1
            if payload[i] == ")":
                i += 1
                rows.append(row)
                break
            if payload[i] == "'":
                i += 1
                buf: list[str] = []
                while i < n:
                    char = payload[i]
                    if char == "\\" and i + 1 < n:
                        nxt = payload[i + 1]
                        mapping = {
                            "0": "\0",
                            "n": "\n",
                            "r": "\r",
                            "t": "\t",
                            "Z": "\x1a",
                            "\\": "\\",
                            "'": "'",
                            '"': '"',
                        }
                        buf.append(mapping.get(nxt, nxt))
                        i += 2
                        continue
                    if char == "'":
                        if i + 1 < n and payload[i + 1] == "'":
                            buf.append("'")
                            i += 2
                            continue
                        i += 1
                        break
                    buf.append(char)
                    i += 1
                row.append("".join(buf))
            elif payload[i : i + 4] == "NULL" and (
                i + 4 == n or payload[i + 4] in ",) \n\r\t"
            ):
                row.append(None)
                i += 4
            else:
                j = i
                while j < n and payload[j] not in ",)":
                    j += 1
                row.append(payload[i:j].strip())
                i = j
            while i < n and payload[i] in " \n\r\t":
                i += 1
            if i < n and payload[i] == ",":
                i += 1
                continue
            if i < n and payload[i] == ")":
                i += 1
                rows.append(row)
                break
            raise RuntimeError(f"SQL parse failed near {payload[i : i + 40]!r}")
    return rows


def load_table(sql: str, table: str) -> list[dict[str, str | None]]:
    match = re.search(rf"CREATE TABLE `{table}` \((.*?)\) ENGINE", sql, re.S)
    if not match:
        raise KeyError(table)
    columns: list[str] = []
    for line in match.group(1).split("\n"):
        line = line.strip()
        if line.startswith("`"):
            columns.append(line.split("`")[1])

    rows: list[dict[str, str | None]] = []
    for insert in re.finditer(rf"INSERT INTO `{table}` VALUES ", sql):
        start = insert.end()
        i = start
        in_str = False
        escaped = False
        while i < len(sql):
            char = sql[i]
            if in_str:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == "'":
                    if i + 1 < len(sql) and sql[i + 1] == "'":
                        i += 1
                    else:
                        in_str = False
            else:
                if char == "'":
                    in_str = True
                elif char == ";":
                    break
            i += 1
        for values in parse_sql_values(sql[start:i]):
            rows.append(dict(zip(columns, values)))
    return rows


def load_dump(path: Path) -> str:
    return path.read_text("utf-8", "replace")
