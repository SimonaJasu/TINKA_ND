"""Stalo žaidimų DUK (FAQ) chatbotas – Decision Tree modelis.

Veikimo eiga:
    vartotojo klausimas
      -> teksto sutvarkymas (mažosios raidės, be diakritikų, be skyrybos)
      -> rašybos klaidų taisymas pagal mokymo žodyną
      -> TF-IDF vektorius (simbolių n-gramos)
      -> Decision Tree nustato intenciją
      -> pasitikėjimo patikra (ar klausimas tikrai panašus į tos intencijos
         mokymo pavyzdžius, o ne į „neatsakomų“ klausimų pavyzdžius)
      -> atsakymas iš žinių bazės arba mandagus atsisakymas

Paleidimas:
    python chatbot.py            # pokalbis konsolėje
    python chatbot.py --debug    # papildomai rodo intenciją ir panašumą
    python chatbot.py --tree     # atspausdina išmoktą sprendimų medį
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import unicodedata
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.tree import DecisionTreeClassifier, export_text

DATA_PATH = Path(__file__).parent / "data" / "faq.json"

FALLBACK_INTENT = "ne_tema"   # intencija, reiškianti „atsakymo neturiu“
SIM_THRESHOLD = 0.30          # mažesnis panašumas -> atsisakome atsakyti
SPELL_CUTOFF = 0.8            # kiek panašus turi būti žodis, kad jį taisytume
RANDOM_STATE = 42             # kad medis kaskart išmoktų vienodai


def normalize(text: str) -> str:
    """Sutvarko tekstą: mažosios raidės, be lietuviškų diakritikų ir skyrybos.

    „Kiek TAŠKŲ reikia?“ -> „kiek tasku reikia“. Taip „taškų“ ir „tasku“
    modeliui tampa tuo pačiu žodžiu.
    """
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


class BoardGamesChatbot:
    """DUK chatbotas: intenciją nustato sprendimų medis (Decision Tree)."""

    def __init__(self, data_path: Path = DATA_PATH, sim_threshold: float = SIM_THRESHOLD):
        self.sim_threshold = sim_threshold
        data = json.loads(Path(data_path).read_text(encoding="utf-8"))
        self.intents = {item["id"]: item for item in data["intencijos"]}

        # Mokymo duomenys: (sutvarkyta formuluotė, intencijos id)
        self.train_texts: list[str] = []
        self.train_labels: list[str] = []
        for item in data["intencijos"]:
            for example in item["pavyzdziai"]:
                self.train_texts.append(normalize(example))
                self.train_labels.append(item["id"])

        # Žodynas rašybos klaidoms taisyti – visi mokymo duomenų žodžiai
        self.vocabulary = sorted({w for t in self.train_texts for w in t.split()})
        self._vocab_set = set(self.vocabulary)

        # TF-IDF pagal simbolių n-gramas: atsparu galūnėms ir rašybos klaidoms
        self.vectorizer = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
        )
        self.train_matrix = self.vectorizer.fit_transform(self.train_texts)

        # Pats modelis – sprendimų medis
        self.tree = DecisionTreeClassifier(criterion="gini", random_state=RANDOM_STATE)
        self.tree.fit(self.train_matrix, self.train_labels)

        # Kiekvienos intencijos mokymo pavyzdžių eilutės (pasitikėjimo patikrai)
        self._rows: dict[str, list[int]] = {}
        for i, label in enumerate(self.train_labels):
            self._rows.setdefault(label, []).append(i)

    # ------------------------------------------------------------------
    def correct_spelling(self, text: str) -> str:
        """Nežinomus žodžius pakeičia panašiausiu žodžiu iš mokymo žodyno.

        „catn“ -> „catan“, „kotru“ -> „kortu“. Trumpi žodžiai (< 4 raidžių)
        netaisomi, nes jiems per lengva rasti klaidingą atitikmenį.
        """
        fixed = []
        for word in text.split():
            if word not in self._vocab_set and len(word) >= 4:
                match = difflib.get_close_matches(word, self.vocabulary, n=1, cutoff=SPELL_CUTOFF)
                if match:
                    word = match[0]
            fixed.append(word)
        return " ".join(fixed)

    def _similarity(self, vector, intent: str) -> float:
        """Didžiausias kosinusinis panašumas į nurodytos intencijos pavyzdžius."""
        return float(cosine_similarity(vector, self.train_matrix[self._rows[intent]]).max())

    def reply(self, question: str) -> dict:
        """Grąžina atsakymą ir tarpinius rezultatus (naudinga demonstruojant)."""
        cleaned = self.correct_spelling(normalize(question))
        result = {
            "klausimas": question,
            "sutvarkytas": cleaned,
            "medzio_intencija": None,
            "panasumas": 0.0,
            "panasumas_ne_tema": 0.0,
            "intencija": FALLBACK_INTENT,
            "atsakymas": self.intents[FALLBACK_INTENT]["atsakymas"],
        }
        if not cleaned:
            result["atsakymas"] = "Parašyk klausimą apie stalo žaidimus (arba „pagalba“)."
            return result

        vector = self.vectorizer.transform([cleaned])
        predicted = self.tree.predict(vector)[0]

        # Pasitikėjimo patikra. Pilnai užaugęs medis visada „tikras 100 %“ ir
        # kokį nors lapą parenka net visai nesusijusiam klausimui, todėl
        # atsakome tik tada, kai klausimas:
        #   1) pakankamai panašus į medžio parinktos intencijos pavyzdžius ir
        #   2) nėra panašesnis į „neatsakomų“ klausimų pavyzdžius.
        similarity = self._similarity(vector, predicted)
        similarity_fallback = self._similarity(vector, FALLBACK_INTENT)

        result["medzio_intencija"] = predicted
        result["panasumas"] = round(similarity, 3)
        result["panasumas_ne_tema"] = round(similarity_fallback, 3)
        confident = similarity >= self.sim_threshold and similarity >= similarity_fallback
        if predicted != FALLBACK_INTENT and confident:
            result["intencija"] = predicted
            result["atsakymas"] = self.intents[predicted]["atsakymas"]
        return result

    def tree_as_text(self) -> str:
        """Išmokto medžio taisyklės tekstu (kokias n-gramas jis tikrina)."""
        names = [f"'{n}'" for n in self.vectorizer.get_feature_names_out()]
        return export_text(self.tree, feature_names=names)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stalo žaidimų DUK chatbotas (Decision Tree)")
    parser.add_argument("--debug", action="store_true", help="rodyti intenciją ir panašumą")
    parser.add_argument("--tree", action="store_true", help="atspausdinti sprendimų medį ir baigti")
    args = parser.parse_args()

    bot = BoardGamesChatbot()

    if args.tree:
        print(bot.tree_as_text())
        print(f"Medžio gylis: {bot.tree.get_depth()}, lapų: {bot.tree.get_n_leaves()}")
        return

    print("=" * 60)
    print(" Stalo žaidimų DUK chatbotas (Decision Tree)")
    print(" Parašyk klausimą. „pagalba“ – temos, „exit“ – baigti.")
    print("=" * 60)
    while True:
        try:
            question = input("\nTu: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nRobotas: Iki!")
            break
        if question.lower() in {"exit", "quit", "q", "baigti"}:
            print("Robotas: Iki! Smagaus žaidimo!")
            break

        result = bot.reply(question)
        print(f"Robotas: {result['atsakymas']}")
        if args.debug:
            print(
                f"   [sutvarkyta: „{result['sutvarkytas']}“ | medis: {result['medzio_intencija']}"
                f" | panašumas: {result['panasumas']} (į ne_tema: {result['panasumas_ne_tema']})"
                f" | galutinė: {result['intencija']}]"
            )
        if result["intencija"] == "atsisveikinimas":
            break


if __name__ == "__main__":
    main()
