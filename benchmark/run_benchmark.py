"""20 klausimų benchmarko vykdymas.

Paleidimas (iš projekto šakninio aplanko):
    python benchmark/run_benchmark.py

Skriptas:
  1. patikrina, kad nė viena benchmarko formuluotė nenaudojama mokymui;
  2. kiekvieną klausimą užduoda chatbotui ir įrašo TIKRĄ jo atsakymą;
  3. įvertina 0 / 1 (1 – parinkta laukiama intencija, t. y. pateiktas teisingas
     atsakymas; neatsakomam klausimui 1 – jei robotas atsisakė atsakyti);
  4. rezultatus išsaugo į benchmark/rezultatai.json;
  5. su --xlsx įrašo juos į benchmarko lentelės lapą „Bandymas“ (stulpeliai C–G).
     Kiti langeliai (pvz., klaidų analizė lape „Rezultatai“) nekeičiami.

    python benchmark/run_benchmark.py --xlsx benchmark/FAQ_Benchmark_LT.xlsx
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from chatbot import BoardGamesChatbot, normalize  # noqa: E402

QUESTIONS_PATH = ROOT / "benchmark" / "benchmark_klausimai.json"
RESULTS_PATH = ROOT / "benchmark" / "rezultatai.json"


def run() -> list[dict]:
    bot = BoardGamesChatbot()
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))["klausimai"]

    seen = set(bot.train_texts)
    leaked = [q["id"] for q in questions if normalize(q["klausimas"]) in seen]
    if leaked:
        raise SystemExit(f"Benchmarko formuluotės naudojamos mokymui: {leaked}")

    rows = []
    for q in questions:
        result = bot.reply(q["klausimas"])
        rows.append({
            **q,
            "tikras_atsakymas": result["atsakymas"],
            "sutvarkytas": result["sutvarkytas"],
            "medzio_intencija": result["medzio_intencija"],
            "galutine_intencija": result["intencija"],
            "panasumas": result["panasumas"],
            "panasumas_ne_tema": result["panasumas_ne_tema"],
            "balas": int(result["intencija"] == q["laukiama_intencija"]),
        })
    return rows


def explanation(row: dict, intents: dict) -> str:
    """Paaiškinimas stulpeliui G: šaltinis ir kaip sistema priėmė sprendimą."""
    sim = f"panašumas {row['panasumas']:.2f} (į ne_tema {row['panasumas_ne_tema']:.2f})"
    tree, final, expected = row["medzio_intencija"], row["galutine_intencija"], row["laukiama_intencija"]
    if expected != "ne_tema":
        text = f"Šaltinis: {intents[expected]['saltinis']}. Medis: {tree}; {sim}."
        if final != expected:
            text += f" KLAIDA: galutinė intencija {final}."
        return text
    if tree == "ne_tema":
        return f"{row['rysys']}. Medis pats parinko ne_tema – robotas atsisakė atsakyti."
    if final == "ne_tema":
        return (f"{row['rysys']}. Medis klydo ({tree}), bet pasitikėjimo patikra atsakymą"
                f" atmetė: {sim}.")
    return f"{row['rysys']}. KLAIDA: robotas atsakė ({tree}), nors turėjo atsisakyti; {sim}."


def fill_xlsx(rows: list[dict], path: Path) -> None:
    """Įrašo rezultatus į lapo „Bandymas“ geltonus laukus (6–25 eilutės)."""
    import openpyxl

    intents = BoardGamesChatbot().intents
    workbook = openpyxl.load_workbook(path)
    sheet = workbook["Bandymas"]
    by_id = {row["id"]: row for row in rows}
    for r in range(6, 26):
        row = by_id[sheet.cell(r, 1).value]
        sheet.cell(r, 3).value = row["klausimas"]
        sheet.cell(r, 4).value = row["laukiamas_atsakymas"]
        sheet.cell(r, 5).value = row["tikras_atsakymas"]
        sheet.cell(r, 6).value = row["balas"]
        sheet.cell(r, 7).value = explanation(row, intents)
        longest = max(len(str(sheet.cell(r, c).value)) for c in (3, 4, 5, 7))
        sheet.row_dimensions[r].height = max(64, 16 * (longest // 42 + 1))
    workbook.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="20 klausimų benchmarkas")
    parser.add_argument("--xlsx", type=Path, help="benchmarko lentelė, kurią užpildyti")
    args = parser.parse_args()

    rows = run()
    RESULTS_PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    groups: dict[str, list[int]] = {}
    for row in rows:
        groups.setdefault(row["grupe"], []).append(row["balas"])
        mark = "OK " if row["balas"] else "XX "
        print(f"{mark}{row['id']:3s} {row['klausimas']}")
        print(f"       medis: {row['medzio_intencija']} | galutinė: {row['galutine_intencija']}"
              f" | panašumas: {row['panasumas']} (į ne_tema: {row['panasumas_ne_tema']})")
    print()
    for group, scores in groups.items():
        print(f"{group:14s} {sum(scores)}/{len(scores)}")
    print(f"{'Iš viso':14s} {sum(r['balas'] for r in rows)}/{len(rows)}")
    print(f"\nRezultatai išsaugoti: {RESULTS_PATH.relative_to(ROOT)}")
    if args.xlsx:
        fill_xlsx(rows, args.xlsx)
        print(f"Lentelė užpildyta: {args.xlsx} (atidarius Excel, sumos persiskaičiuos)")


if __name__ == "__main__":
    main()
