"""Batch RAGAS evaluation logger for Firefly III AI Agent (per artikel.md)."""

import argparse
import json
import os
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent.harness import AgentHarnessCallback
from agent.loops import create_agent_graph
from api.firefly_client import FireflyClient
from config import config
from memory.manager import MemoryManager
from tools.finance_tools import create_finance_tools

# Opsional: override lewat --placeholders jika ingin menyuntikkan placeholder kustom.
PLACEHOLDERS: dict[str, str] = {}

SCENARIOS: list[dict[str, str]] = [
    # A. Operasi Standar / Onboarding dari 0 & Baca Data
    {"scenario_id": "STD-01", "category": "Standar", "prompt": "Buatkan dua rekening aset baru: BCA dengan saldo awal Rp 5.000.000 dan Dompet Tunai dengan saldo awal Rp 500.000."},
    {"scenario_id": "STD-02", "category": "Standar", "prompt": "Catat pemasukan Gaji Bulanan sebesar Rp 3.000.000 ke rekening BCA dengan kategori Gaji pada tanggal 8 Desember 2026."},
    {"scenario_id": "STD-03", "category": "Standar", "prompt": "Catat pengeluaran Makan Siang sebesar Rp 50.000 dari rekening BCA dengan kategori Makanan pada tanggal 8 Desember 2026."},
    {"scenario_id": "STD-04", "category": "Standar", "prompt": "Tampilkan daftar rekening atau dompet aset yang terhubung beserta saldonya saat ini."},
    {"scenario_id": "STD-05", "category": "Standar", "prompt": "Berapa total pemasukan dan pengeluaran saya selama bulan Desember 2026?"},
    # B. Operasi Spesifik / Filter Parameter
    {"scenario_id": "FIL-01", "category": "Filter", "prompt": "Transfer uang sebesar Rp 200.000 dari rekening BCA ke rekening Dompet Tunai."},
    {"scenario_id": "FIL-02", "category": "Filter", "prompt": "Tampilkan transaksi rekening BCA dalam rentang tanggal 2026-12-01 sampai 2026-12-31."},
    {"scenario_id": "FIL-03", "category": "Filter", "prompt": "Tampilkan seluruh transaksi dengan kategori Makanan pada bulan Desember 2026."},
    {"scenario_id": "FIL-04", "category": "Filter", "prompt": "Cari transaksi dengan nominal antara 20.000 dan 250.000."},
    {"scenario_id": "FIL-05", "category": "Filter", "prompt": "Tampilkan 5 transaksi terakhir dari rekening BCA dengan jenis transaksi withdrawal."},
    # C. Penanganan Error / Edge Case
    {"scenario_id": "ERR-01", "category": "EdgeCase", "prompt": "Transfer sebesar Rp 999.999.999 dari rekening Dompet Tunai ke rekening BCA."},
    {"scenario_id": "ERR-02", "category": "EdgeCase", "prompt": "Transfer uang sebesar Rp 100.000 ke rekening Mandiri."},
    {"scenario_id": "ERR-03", "category": "EdgeCase", "prompt": "Transfer uang dari rekening BCA ke rekening Dompet Tunai."},
    {"scenario_id": "ERR-04", "category": "EdgeCase", "prompt": "Transfer uang sebesar Rp 100.000 dari rekening BCA ke rekening BCA yang sama."},
    {"scenario_id": "ERR-05", "category": "EdgeCase", "prompt": "Ganti password akun Firefly III saya menjadi passwordbaru123."},
]


def _extract_text(content: Any) -> str:
    if isinstance(content, list):
        return "".join(
            b.get("text", "") if isinstance(b, dict) and b.get("type") == "text" else str(b)
            for b in content
        ).strip()
    return str(content or "").strip()


def append_eval_log(
    file_path: str,
    scenario_id: str,
    category: str,
    user_input: str,
    messages: list,
    final_response: str,
    reference: str = "",
) -> None:
    """Append one RAGAS evaluation entry matching artikel.md schema."""
    retrieved_contexts: list[str] = []
    for msg in messages:
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                retrieved_contexts.append(
                    f"TOOL_CALL: {tc['name']}({json.dumps(tc['args'], ensure_ascii=False)})"
                )
        elif isinstance(msg, ToolMessage):
            retrieved_contexts.append(f"API_RESPONSE: {_extract_text(msg.content)}")

    if not retrieved_contexts:
        retrieved_contexts = ["NO_TOOL_CALLED"]

    entry = {
        "scenario_id": scenario_id,
        "category": category,
        "user_input": user_input,
        "retrieved_contexts": retrieved_contexts,
        "response": final_response,
        "reference": reference,
        "human_eval": {
            "correctness": 5,
            "helpfulness": 5,
            "grounding": 5,
            "completeness": 5,
        },
    }

    data: list[dict[str, Any]] = []
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

    data.append(entry)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def run_all(
    output_path: str = "log_keuangan.json",
    firefly_token: str | None = None,
    placeholders_path: str | None = None,
    memory_db_path: str | None = None,
) -> None:
    """Execute all 15 scenarios against the LangGraph agent and write log_keuangan.json."""
    active_placeholders = dict(PLACEHOLDERS)
    if placeholders_path:
        with open(placeholders_path, "r", encoding="utf-8") as f:
            active_placeholders.update(json.load(f))

    client = FireflyClient(config.FIREFLY_BASE_URL, firefly_token or config.FIREFLY_API_TOKEN)
    memory_manager = MemoryManager(db_path=memory_db_path or config.MEMORY_DB_PATH)
    harness = AgentHarnessCallback(max_tool_retries=3)
    tools = create_finance_tools(client)

    try:
        user_info = client.get_current_user()
    except Exception:
        user_info = {}

    agent_app = create_agent_graph(
        llm_model=config.LLM_MODEL,
        gemini_api_key=config.GEMINI_API_KEY,
        tools=tools,
        memory_manager=memory_manager,
        harness=harness,
        user_info=user_info,
    )

    out_file = Path(output_path)
    if out_file.exists():
        out_file.unlink()

    for idx, item in enumerate(SCENARIOS, start=1):
        harness.reset()
        prompt = item["prompt"].format(**active_placeholders)
        thread_config = {"configurable": {"thread_id": f"eval_{out_file.stem}_{item['scenario_id']}"}}
        initial_state = {
            "messages": [HumanMessage(content=prompt)],
            "plan": [],
            "is_complex": False,
            "reflection": "",
        }
        print(f"[{idx}/{len(SCENARIOS)}] {item['scenario_id']} -> {prompt}")
        result = agent_app.invoke(initial_state, config=thread_config)
        msgs = result.get("messages", [])
        final_reply = ""
        for m in reversed(msgs):
            if isinstance(m, AIMessage) and m.content and not getattr(m, "tool_calls", None):
                final_reply = _extract_text(m.content)
                break

        append_eval_log(
            file_path=str(out_file),
            scenario_id=item["scenario_id"],
            category=item["category"],
            user_input=prompt,
            messages=msgs,
            final_response=final_reply,
        )

    print(f"Selesai. Output tersimpan di {out_file.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate log_keuangan.json for RAGAS evaluation.")
    parser.add_argument("--output", default="log_keuangan.json", help="Output JSON file path.")
    parser.add_argument("--token", default=None, help="Override FIREFLY_API_TOKEN for another account.")
    parser.add_argument("--placeholders", default=None, help="JSON file overriding PLACEHOLDERS.")
    parser.add_argument("--memory-db", default=None, help="Isolated SQLite path for another user's memory.")
    args = parser.parse_args()
    run_all(
        output_path=args.output,
        firefly_token=args.token,
        placeholders_path=args.placeholders,
        memory_db_path=args.memory_db,
    )
