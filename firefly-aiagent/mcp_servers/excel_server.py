"""Local Excel (.xlsx) MCP Server over stdio using FastMCP and openpyxl."""

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote
from zipfile import BadZipFile

from mcp.server.fastmcp import FastMCP
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

EXCEL_DIR = Path(
    os.getenv(
        "EXCEL_MCP_DIR",
        str(Path(__file__).resolve().parent.parent / "data" / "excel"),
    )
).resolve()
EXCEL_DIR.mkdir(parents=True, exist_ok=True)

mcp = FastMCP("ExcelMCP")


def _safe_path(filename: str) -> Path:
    """Resolve filename inside EXCEL_DIR and block path traversal."""
    clean = filename.strip()
    if not clean:
        raise ValueError("Filename cannot be empty.")
    if not clean.lower().endswith(".xlsx"):
        clean = f"{clean}.xlsx"
    target = (EXCEL_DIR / clean).resolve()
    if EXCEL_DIR not in target.parents and target != EXCEL_DIR:
        raise ValueError(f"Path '{filename}' escapes allowed Excel directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


@mcp.tool()
def list_excel_files() -> str:
    """List all .xlsx files available in the Excel workspace folder."""
    files = sorted(
        p.relative_to(EXCEL_DIR).as_posix()
        for p in EXCEL_DIR.rglob("*.xlsx")
        if not p.name.startswith("~$")
    )
    if not files:
        return f"No .xlsx files found in {EXCEL_DIR}."
    return f"Found {len(files)} file(s) in {EXCEL_DIR}:\n" + "\n".join(f"- {f}" for f in files)


@mcp.tool()
def list_excel_sheets(filename: str) -> str:
    """List all sheet names inside an .xlsx workbook."""
    path = _safe_path(filename)
    if not path.exists():
        return f"File not found: {path.name}"
    wb = load_workbook(path, read_only=True)
    try:
        return f"Sheets in {path.name}: {', '.join(wb.sheetnames)}"
    finally:
        wb.close()


def _save_atomic(wb: Workbook, path: Path) -> None:
    """Write workbook to a temp file then replace target atomically to prevent Bad CRC-32 corruption."""
    tmp_path = path.with_name(f".tmp_{path.name}")
    try:
        wb.save(tmp_path)
        wb.close()
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@mcp.tool()
def create_excel_sheet(
    filename: str,
    headers: list[str],
    rows: list[list[Any]],
    sheet_name: str = "Sheet1",
) -> str:
    """Create or overwrite a sheet in an .xlsx file with headers and data rows."""
    path = _safe_path(filename)
    try:
        if not path.exists():
            wb = Workbook()
            ws = wb.active
            ws.title = sheet_name
        else:
            wb = load_workbook(path)
            if sheet_name in wb.sheetnames:
                wb.remove(wb[sheet_name])
            ws = wb.create_sheet(title=sheet_name)

        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append(list(row))

        _save_atomic(wb, path)
        dl_url = f"/api/excel/download/{quote(path.name)}"
        return f"Saved {len(rows)} row(s) to '{path}' (sheet: '{sheet_name}'). Download URL: {dl_url}"
    except PermissionError:
        return f"File '{path.name}' sedang dibuka di Excel/aplikasi lain. Tutup file tersebut atau gunakan nama file baru."
    except BadZipFile:
        return f"File '{path.name}' rusak (Bad CRC-32). Hapus file lama atau gunakan nama file baru."


@mcp.tool()
def append_excel_rows(
    filename: str,
    rows: list[list[Any]],
    sheet_name: str = "Sheet1",
) -> str:
    """Append data rows to an existing sheet (or create workbook if missing)."""
    path = _safe_path(filename)
    try:
        if not path.exists():
            wb = Workbook()
            ws = wb.active
            ws.title = sheet_name
        else:
            wb = load_workbook(path)
            ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.create_sheet(title=sheet_name)

        for row in rows:
            ws.append(list(row))

        _save_atomic(wb, path)
        dl_url = f"/api/excel/download/{quote(path.name)}"
        return f"Appended {len(rows)} row(s) to '{path}' (sheet: '{sheet_name}'). Download URL: {dl_url}"
    except PermissionError:
        return f"File '{path.name}' sedang dibuka di Excel/aplikasi lain. Tutup file tersebut atau gunakan nama file baru."
    except BadZipFile:
        return f"File '{path.name}' rusak (Bad CRC-32). Hapus file lama atau gunakan nama file baru."


@mcp.tool()
def read_excel_sheet(
    filename: str,
    sheet_name: str = "",
    max_rows: int = 100,
) -> str:
    """Read rows from an .xlsx sheet and return them as JSON."""
    path = _safe_path(filename)
    if not path.exists():
        return f"File not found: {path.name}"
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        target_sheet = sheet_name or wb.sheetnames[0]
        if target_sheet not in wb.sheetnames:
            return f"Sheet '{target_sheet}' not found. Available: {', '.join(wb.sheetnames)}"
        ws = wb[target_sheet]
        data = [list(r) for _, r in zip(range(max_rows), ws.iter_rows(values_only=True))]
        return json.dumps(
            {"file": str(path), "sheet": target_sheet, "row_count": len(data), "rows": data},
            ensure_ascii=False,
            default=str,
        )
    finally:
        wb.close()


if __name__ == "__main__":
    mcp.run(transport="stdio")
