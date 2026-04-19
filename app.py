#http://127.0.0.1:5000
from flask import Flask, render_template, request

app = Flask(__name__)

LOESUNGSWORT = "katze"
WORTLAENGE = len(LOESUNGSWORT)
MAX_VERSUCHE = 6

# Prototyp-Zustand
versuche = []
nicht_vorhanden = set()
falsche_stelle = {}        # buchstabe -> set(positionen)
richtige_stellen = [None] * WORTLAENGE
bereits_verwendet = set()


def neues_spiel():
    global versuche, nicht_vorhanden, falsche_stelle, richtige_stellen, bereits_verwendet
    versuche = []
    nicht_vorhanden = set()
    falsche_stelle = {}
    richtige_stellen = [None] * WORTLAENGE
    bereits_verwendet = set()


def pruefe_wort(wort: str, loesung: str):
    """
    Feedback pro Position:
    - richtig
    - falsche_stelle
    - nicht_vorhanden
    """
    feedback = [None] * len(wort)
    loesung_chars = list(loesung)
    benutzte_loesungspositionen = set()

    # 1. Richtige Stellen
    for i, buchstabe in enumerate(wort):
        if buchstabe == loesung[i]:
            feedback[i] = {
                "buchstabe": buchstabe,
                "status": "richtig",
                "text": f"{buchstabe} ist an Position {i + 1} richtig."
            }
            benutzte_loesungspositionen.add(i)

    # 2. Falsche Stelle / nicht vorhanden
    for i, buchstabe in enumerate(wort):
        if feedback[i] is not None:
            continue

        gefunden = False
        for j, loesungsbuchstabe in enumerate(loesung_chars):
            if j in benutzte_loesungspositionen:
                continue
            if buchstabe == loesungsbuchstabe:
                gefunden = True
                benutzte_loesungspositionen.add(j)
                break

        if gefunden:
            feedback[i] = {
                "buchstabe": buchstabe,
                "status": "falsche_stelle",
                "text": f"{buchstabe} kommt vor, aber nicht an Position {i + 1}."
            }
        else:
            feedback[i] = {
                "buchstabe": buchstabe,
                "status": "nicht_vorhanden",
                "text": f"{buchstabe} kommt nicht vor."
            }

    return feedback


def aktualisiere_wissensstand(wort: str, feedback: list):
    global nicht_vorhanden, falsche_stelle, richtige_stellen, bereits_verwendet

    for i, eintrag in enumerate(feedback):
        buchstabe = eintrag["buchstabe"]
        status = eintrag["status"]

        bereits_verwendet.add(buchstabe)

        if status == "richtig":
            richtige_stellen[i] = buchstabe

        elif status == "falsche_stelle":
            if buchstabe not in falsche_stelle:
                falsche_stelle[buchstabe] = set()
            falsche_stelle[buchstabe].add(i)

        elif status == "nicht_vorhanden":
            statussen = [x["status"] for x in feedback if x["buchstabe"] == buchstabe]
            if "richtig" not in statussen and "falsche_stelle" not in statussen:
                nicht_vorhanden.add(buchstabe)


def loesungsfortschritt():
    return "".join(b if b is not None else "_" for b in richtige_stellen)


def noch_nicht_verwendet_text():
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    noch_nicht = [b for b in alphabet if b not in bereits_verwendet]
    return ", ".join(noch_nicht) if noch_nicht else "keine"


def bereits_verwendet_text():
    return ", ".join(sorted(bereits_verwendet)) if bereits_verwendet else "keine"


def falsche_stelle_text():
    if not falsche_stelle:
        return "keine"

    teile = []
    for buchstabe in sorted(falsche_stelle.keys()):
        positionen = sorted(falsche_stelle[buchstabe])
        positionen_text = ", ".join(str(p + 1) for p in positionen)
        teile.append(f"{buchstabe} nicht an Position {positionen_text}")
    return "; ".join(teile)


def richtige_text():
    teile = []
    for i, buchstabe in enumerate(richtige_stellen):
        if buchstabe is not None:
            teile.append(f"Position {i + 1}: {buchstabe}")
    return "; ".join(teile) if teile else "keine"


def render_startseite(fehler=None, erfolg=None, aktuelles_wort=""):
    return render_template(
        "index.html",
        wortlaenge=WORTLAENGE,
        max_versuche=MAX_VERSUCHE,
        versuche=versuche,
        fehler=fehler,
        erfolg=erfolg,
        aktuelles_wort=aktuelles_wort,
        fortschritt=loesungsfortschritt(),
        noch_nicht_verwendet_text=noch_nicht_verwendet_text(),
        bereits_verwendet_text=bereits_verwendet_text(),
        falsche_stelle_text=falsche_stelle_text(),
        richtige_text=richtige_text(),
        richtige_stellen=richtige_stellen,
        falsche_stelle={k: sorted(v) for k, v in falsche_stelle.items()},
        nicht_vorhanden=sorted(nicht_vorhanden)
    )


@app.route("/", methods=["GET"])
def startseite():
    return render_startseite()


@app.route("/pruefen", methods=["POST"])
def pruefen():
    action = request.form.get("action", "pruefen")
    wort = request.form.get("wort", "").strip().lower()

    if action == "neu":
        neues_spiel()
        return render_startseite(erfolg="Neues Spiel gestartet.")

    if len(versuche) >= MAX_VERSUCHE:
        return render_startseite(
            fehler=f"Du hast bereits {MAX_VERSUCHE} Versuche verbraucht."
        )

    if not wort:
        return render_startseite(fehler="Bitte gib ein Wort ein.")

    if len(wort) != WORTLAENGE:
        return render_startseite(
            fehler=f"Das Wort muss genau {WORTLAENGE} Buchstaben haben.",
            aktuelles_wort=wort
        )

    feedback = pruefe_wort(wort, LOESUNGSWORT)
    aktualisiere_wissensstand(wort, feedback)

    versuche.append({
        "nummer": len(versuche) + 1,
        "wort": wort
    })

    if wort == LOESUNGSWORT:
        return render_startseite(
            erfolg=f"Wort gelöst. Das Lösungswort ist {LOESUNGSWORT}."
        )

    if len(versuche) >= MAX_VERSUCHE:
        return render_startseite(
            erfolg=f"Alle Versuche aufgebraucht. Das Lösungswort war {LOESUNGSWORT}."
        )

    return render_startseite()


if __name__ == "__main__":
    app.run(debug=True)