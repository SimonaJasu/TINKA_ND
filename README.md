# Stalo žaidimų DUK chatbotas (Decision Tree)

Namų darbo variantas: **Board Games Chatbot – Decision Tree modelis**.

Paprastas DUK (FAQ) chatbotas, atsakantis į klausimus apie populiarių stalo žaidimų
taisykles. Sukurtas nuo nulio su Python ir scikit-learn – gatavos chatbotų platformos
(DialogFlow, Rasa, Bot Framework ir pan.) nenaudojamos.

## Kaip paleisti

Reikia Python 3.10 arba naujesnės versijos.

```bash
git clone <repozitorijos nuoroda>
cd board-games-chatbot
pip install -r requirements.txt
```

**Konsolėje:**

```bash
python chatbot.py            # pokalbis
python chatbot.py --debug    # papildomai rodo, ką nusprendė modelis
python chatbot.py --tree     # atspausdina išmoktą sprendimų medį
```

**Naršyklėje (Flask):**

```bash
python app.py
```

ir atidaryti <http://127.0.0.1:5000>.

Modelio atskirai mokyti nereikia – jis išmokomas iš `data/faq.json` kaskart paleidus
programą (tai trunka mažiau nei sekundę).

## Pavyzdiniai klausimai demonstracijai

```
Tu: Kiek taškų reikia, kad laimėtum Catan?
Robotas: „Catan“ laimi žaidėjas, kuris savo ėjimo metu pirmas surenka 10 pergalės taškų.

Tu: kiek pinigu duoda monopolio pradzioj
Robotas: Klasikiniame „Monopolyje“ kiekvienas žaidėjas žaidimo pradžioje iš banko gauna 1500.

Tu: Kaip šachmatuose vaikšto žirgas?
Robotas: Šachmatuose žirgas juda „L“ raide: du langelius viena kryptimi ir vieną langelį
         statmenai. Tai vienintelė figūra, galinti peršokti kitas figūras.

Tu: Po kiek kortų dalinama UNO?
Robotas: UNO žaidimo pradžioje kiekvienam žaidėjui išdalijama po 7 kortas.

Tu: kiek kaladeliu jengoj
Robotas: „Jenga“ bokštas statomas iš 54 medinių kaladėlių – 18 aukštų po 3 kaladėles.

Tu: Kiek šaškių turi žaidėjas?
Robotas: Klasikinėse šaškėse (8×8 langelių lenta) kiekvienas žaidėjas pradeda su 12 šaškių.

Tu: Kiek kainuoja Dixit?
Robotas: Atsiprašau, atsakymo į šį klausimą savo žinių bazėje neturiu, todėl nespėliosiu. …
```

Parašius `pagalba`, robotas išvardija visas temas.

## Kaip tai veikia

```
vartotojo klausimas
   │
   ▼
1. Teksto sutvarkymas      mažosios raidės, be diakritikų ir skyrybos
   │                       („Kiek TAŠKŲ?“ → „kiek tasku“)
   ▼
2. Rašybos taisymas        nežinomas žodis keičiamas panašiausiu iš mokymo žodyno
   │                       („catn“ → „catan“; Python difflib, riba 0,8)
   ▼
3. TF-IDF vektorius        simbolių 3–5 n-gramos (atsparu galūnėms ir klaidoms)
   │
   ▼
4. Decision Tree           DecisionTreeClassifier nustato intenciją (1 iš 17)
   │
   ▼
5. Pasitikėjimo patikra    ar klausimas pakankamai panašus į tos intencijos pavyzdžius
   │                       (kosinusinis panašumas ≥ 0,30) ir ar nėra panašesnis
   │                       į „neatsakomų“ klausimų pavyzdžius
   ▼
atsakymas iš žinių bazės  arba  mandagus atsisakymas
```

Kodėl reikia 5 žingsnio: pilnai užaugęs sprendimų medis visada „tikras 100 %“ ir kokį
nors lapą parenka net visiškai nesusijusiam klausimui. Todėl intenciją parenka medis,
o atskira patikra tik nusprendžia, ar tuo sprendimu galima pasitikėti. Jei ne – robotas
atsisako atsakyti ir nespėlioja.

Intencijos: 12 DUK klausimų, 4 pokalbio (pasisveikinimas, atsisveikinimas, padėka,
pagalba) ir `ne_tema` – neatsakomi klausimai.

## Projekto struktūra

| Failas | Paskirtis |
|---|---|
| `chatbot.py` | Visas chatbotas ir konsolinė programa |
| `app.py`, `templates/index.html` | Paprasta web sąsaja (Flask) |
| `data/faq.json` | Žinių bazė: atsakymai, šaltiniai ir mokymo formuluotės (232) |
| `data/test_klausimai.json` | 58 nematytos formuluotės modeliui tikrinti |
| `data/papildomi_klausimai.json` | 13 papildomų „sunkių“ klausimų silpnosioms vietoms rasti |
| `evaluate.py` | Patikra su nematytomis formuluotėmis |
| `benchmark/benchmark_klausimai.json` | 20 benchmarko klausimų ir laukiami atsakymai |
| `benchmark/run_benchmark.py` | Benchmarko vykdymas ir lentelės pildymas |
| `benchmark/FAQ_Benchmark_LT.xlsx` | Užpildyta benchmarko rezultatų lentelė |
| `benchmark/rezultatai.json` | Tie patys rezultatai JSON formatu |

## Duomenys ir jų šaltiniai

Klausimų–atsakymų rinkinys yra `data/faq.json`. Atsakymai parašyti autoriaus pagal viešai
skelbiamas oficialias žaidimų taisykles; mokymo formuluotės (po 10–12 kiekvienai
intencijai ir 46 neatsakomų klausimų pavyzdžiai) sukurtos autoriaus. Asmens duomenų nėra.

| Nr. | Klausimas | Atsakymas | Šaltinis |
|---|---|---|---|
| 1 | Kiek taškų reikia norint laimėti Catan? | 10 pergalės taškų | Catan taisyklės (Catan GmbH / Kosmos) |
| 2 | Kiek žaidėjų gali žaisti Catan? | 3–4 (su papildymu 5–6) | Catan taisyklės |
| 3 | Kiek pinigų gaunama Monopolio pradžioje? | 1500 | Monopoly taisyklės (Hasbro) |
| 4 | Kiek gaunama praėjus „Startą“ Monopolyje? | 200 | Monopoly taisyklės (Hasbro) |
| 5 | Kaip šachmatuose juda žirgas? | „L“ raide, gali peršokti figūras | FIDE šachmatų taisyklės, 3 str. |
| 6 | Kiek figūrų turi žaidėjas šachmatuose? | 16 (iš viso 32) | FIDE šachmatų taisyklės, 2 str. |
| 7 | Po kiek kortų dalinama UNO? | Po 7 | UNO taisyklės (Mattel) |
| 8 | Kiek vagonėlių gauna žaidėjas Ticket to Ride? | 45 | Ticket to Ride taisyklės (Days of Wonder) |
| 9 | Kiek kaladėlių yra Jenga? | 54 (18 aukštų po 3) | Jenga taisyklės (Hasbro) |
| 10 | Kiek taškų reikia norint laimėti Dixit? | 30 | Dixit taisyklės (Libellud) |
| 11 | Kiek šaškių turi žaidėjas? | 12 (8×8 lenta) | Klasikinių šaškių taisyklės |
| 12 | Koks Pandemic tikslas? | Kooperacinis – kartu atrasti 4 vaistus | Pandemic taisyklės (Z-Man Games) |

## Tikrinimas

Mokymo, tikrinimo ir benchmarko formuluotės laikomos atskiruose failuose. Skriptai
automatiškai patikrina, kad tikrinimo ir benchmarko formuluočių nėra mokymo duomenyse.

```bash
python evaluate.py                                # 58 nematytos formuluotės
python evaluate.py data/papildomi_klausimai.json  # 13 „sunkių“ klausimų
python benchmark/run_benchmark.py                 # 20 klausimų benchmarkas
```

| Rinkinys | Rezultatas | Pastaba |
|---|---|---|
| Nematytos formuluotės (`test_klausimai.json`) | 55 / 58 (95 %) | Pagal šį rinkinį parinkti nustatymai (n-gramų ilgis, slenkstis 0,30) |
| 20 klausimų benchmarkas | 20 / 20 | Klausimai užrašyti prieš bandymą, paleista vieną kartą, po to nieko nekeista |
| Papildomi „sunkūs“ klausimai | 6 / 13 (46 %) | Parašyti po benchmarko, specialiai ieškant klaidų |

Benchmarko rezultatas (5/5 tiesioginiai, 5/5 perfrazuoti, 5/5 su klaidomis,
5/5 neatsakomi) yra optimistinis: ir mokymo formuluotes, ir bandymo klausimus rašė tas
pats autorius, todėl jie panašaus stiliaus. Tikrąsias sistemos ribas geriau parodo
papildomi klausimai.

## Kada sistema suklysta ir ką pakeisčiau

Visi pavyzdžiai – tikri sistemos atsakymai (`python evaluate.py data/papildomi_klausimai.json`).

1. **Tas pats žaidimas, bet kitas faktas, kurio bazėje nėra.**
   „Kiek kortų yra UNO kaladėje?“ → atsako „po 7 kortas“; „Kiek langelių turi šachmatų
   lenta?“ → atsako apie Monopolio „Startą“. Medis intenciją atpažįsta daugiausia iš
   žaidimo pavadinimo n-gramos, o panašumo patikra tokio klausimo neatmeta, nes jis iš
   tiesų panašus į mokymo pavyzdžius. Tai pavojingiausia klaida – robotas atsako
   užtikrintai, bet ne į tą klausimą.
2. **Klausimas be žaidimo pavadinimo.** „Kiek pinigų gauni už Startą?“ → atsisako
   atsakyti, nes medis pirmiausia tikrina pavadinimo n-gramas (pvz., „monop“).
3. **Stipriai sutrumpinti žodžiai.** „kiek tsk reik katane“ → supainioja su Catan
   žaidėjų skaičiumi: rašybos taisymas veikia tik 4+ raidžių žodžiams ir tik panašiems
   į žodyno žodžius.
4. **Kita kalba.** „How many cards do you get in UNO?“ → atsisako; mokymo duomenys tik
   lietuviški.
5. **Mažos persvaros.** „Kaip šachmatuose juda žirgas?“ atsakomas teisingai, bet
   panašumas į `ne_tema` pavyzdį „Kaip šachmatuose juda rikis?“ beveik toks pat
   (0,74 prieš 0,68).

**Ką pakeisčiau:**

- Pirmiausia – papildyčiau mokymo duomenis: prie kiekvieno žaidimo į `ne_tema`
  įtraukčiau po 3–5 klausimus apie tą patį žaidimą, bet kitą faktą, ir pridėčiau
  formuluočių be žaidimo pavadinimo.
- Vienas medis nestabilus: pakeitus kelis mokymo pavyzdžius, jis gali išaugti visai
  kitoks. Stabilesnis variantas – daug medžių (Random Forest), bet tai jau būtų kitas
  modelis nei numatyta variante.
- Kiekvieną pakeitimą tikrinčiau atskiroje kopijoje su nauju, mokymui nenaudotu klausimų
  rinkiniu ir lyginčiau su dabartine versija.

## Naudotos bibliotekos

- [scikit-learn](https://scikit-learn.org/) – `TfidfVectorizer`, `DecisionTreeClassifier`, kosinusinis panašumas
- [Flask](https://flask.palletsprojects.com/) – web sąsaja
- [openpyxl](https://openpyxl.readthedocs.io/) – tik benchmarko lentelei pildyti
- Python standartinė biblioteka (`difflib`, `unicodedata`, `re`, `json`)
