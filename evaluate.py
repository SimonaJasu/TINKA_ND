"""Modelio patikra su nematytomis formuluotėmis (data/test_klausimai.json).

Paleidimas:
    python evaluate.py                                # data/test_klausimai.json
    python evaluate.py data/papildomi_klausimai.json  # kitas klausimų failas

Šio rinkinio formuluotės mokymui nenaudojamos. Pagal jį (o ne pagal 20 klausimų
benchmarką) buvo parinkti modelio nustatymai: n-gramų ilgis ir panašumo slenkstis.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from chatbot import BoardGamesChatbot, normalize

TEST_PATH = Path(__file__).parent / "data" / "test_klausimai.json"


def main() -> None:
    bot = BoardGamesChatbot()
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else TEST_PATH
    tests = json.loads(path.read_text(encoding="utf-8"))["klausimai"]

    # Saugiklis: testo formuluotės negali sutapti su mokymo formuluotėmis
    seen = set(bot.train_texts)
    leaked = [t["klausimas"] for t in tests if normalize(t["klausimas"]) in seen]
    if leaked:
        raise SystemExit(f"Šios testo formuluotės yra mokymo duomenyse: {leaked}")

    per_intent = defaultdict(lambda: [0, 0])  # intencija -> [teisingi, visi]
    errors = []
    for test in tests:
        result = bot.reply(test["klausimas"])
        ok = result["intencija"] == test["intencija"]
        per_intent[test["intencija"]][0] += ok
        per_intent[test["intencija"]][1] += 1
        if not ok:
            errors.append((test, result))

    total = len(tests)
    correct = total - len(errors)
    print(f"Mokymo formuluočių: {len(bot.train_texts)}, intencijų: {len(bot.intents)}")
    print(f"Medžio gylis: {bot.tree.get_depth()}, lapų: {bot.tree.get_n_leaves()}")
    print(f"\n{path.name}: {correct}/{total} teisingai ({correct / total:.0%})\n")
    for intent, (good, count) in per_intent.items():
        print(f"  {intent:20s} {good}/{count}")

    if errors:
        print("\nKlaidos:")
        for test, result in errors:
            print(f"  „{test['klausimas']}“")
            print(
                f"      laukta: {test['intencija']} | medis: {result['medzio_intencija']}"
                f" | galutinė: {result['intencija']} | panašumas: {result['panasumas']}"
                f" (į ne_tema: {result['panasumas_ne_tema']})"
            )


if __name__ == "__main__":
    main()
