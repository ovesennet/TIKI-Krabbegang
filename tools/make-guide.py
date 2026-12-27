#!/usr/bin/env python3
"""make-guide.py - the player's guide (Norwegian), as release/Spilleveiledning.pdf.

The pictures are from the game (img/spill-*.png). Edge, without a window, makes the PDF.
"""
import base64, io, os, subprocess, sys, tempfile
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = [os.path.join(os.environ.get(v, ""), r"Microsoft\Edge\Application\msedge.exe") for v in ("ProgramFiles(x86)", "ProgramFiles")]
def inline(im):
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
pic = lambda n: Image.open(os.path.join(ROOT, "img", f"spill-{n}.png"))
def shot(n, text): return f'<figure><img src="{inline(pic(n))}" alt="{text}"><figcaption>{text}</figcaption></figure>'
def icon(i):                                    # a skill's button, from the panel
    return f'<img class="i" src="{inline(pic("jungel").crop((9 + i * 96, 699, 90 + i * 96, 762)))}" alt="">'
def table(head, rows): return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
key = lambda t: f"<kbd>{t}</kbd>"

SKILLS = [("Klatre", "Klatrer opp loddrette vegger. Varer hele brettet. Skallet blir gult."),
    ("Sveve", "Åpner en maneteskjerm og tåler alle fall. Varer hele brettet. Skallet blir blått."),
    ("Smelle", "Teller ned i fem sekunder og sprenger et rundt hull. Krabben går tapt."),
    ("Stoppe", "Står stille og snur alle som kommer. Kan bare fjernes med Smelle, eller ved at bakken under blir borte."),
    ("Bygge", "Legger tolv trinn på skrå oppover. De tre siste klikker. Gi Bygge på nytt for å bygge videre."),
    ("Bore", "Graver rett fram til det er åpent på den andre siden."),
    ("Hakke", "Graver på skrå nedover."),
    ("Grave", "Graver rett ned til bunnen er gjennomhullet.")]
KEYS = [(key("PILENE"), "Flytt siktet. Bildet følger med."), (key("TAB"), "Hopp til neste krabbe som kan få evnen, og følg den."),
    (key("1") + "–" + key("8"), "Velg evne."), (key("MELLOMROM"), "Gi evnen til krabben i siktet."),
    (key("+") + " " + key("−"), "Slipp krabbene raskere eller saktere ut av luka."), (key("P"), "Pause. Du kan fortsatt se deg om og gi evner."),
    (key("F"), "Hurtig, så lenge du holder den nede."), (key("L"), "Lyd og musikk av og på."), (key("S") + " to ganger", "Smell alle, når brettet ikke kan reddes."),
    (key("R"), "Prøv brettet på nytt."), (key("H") + " eller " + key("HJELP"), "Vis tastene. Spillet venter imens."), (key("BRYT"), "Tilbake til menyen.")]

HTML = f"""<!DOCTYPE html><html lang="nb"><meta charset="utf-8"><title>Krabbegang – spilleveiledning</title><style>
@page {{ size: A4; margin: 17mm 18mm }}
body {{ font: 10pt/1.4 "Segoe UI", Arial, sans-serif; color: #1c1c28; margin: 0 }}
h1 {{ font-size: 25pt; margin: 0 0 2mm; color: #a3245c }} h2 {{ font-size: 14.5pt; margin: 5mm 0 1.5mm; color: #0a2c8c; break-after: avoid }}
p, ul {{ margin: 0 0 2.5mm }} ul {{ padding-left: 5mm }} li {{ margin-bottom: 1mm }}
table {{ border-collapse: collapse; width: 100%; margin: 1mm 0 3mm }} tr {{ break-inside: avoid }}
th {{ text-align: left; border-bottom: 1.5px solid #0a2c8c; padding: 1mm 2mm }} td {{ border-bottom: 1px solid #ccd; padding: 1.1mm 2mm; vertical-align: middle }}
td:first-child, td b, kbd {{ white-space: nowrap }} kbd {{ font: 600 9pt Consolas, monospace; border: 1px solid #889; border-radius: 3px; padding: 0 1.2mm; background: #f3f3f8 }}
figure {{ margin: 0; break-inside: avoid }} figure img {{ width: 100%; image-rendering: pixelated; display: block }} figcaption {{ font-size: 9pt; color: #556; margin-top: 1mm }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; margin: 3mm 0; width: 112mm }} .i {{ height: 6.6mm; image-rendering: pixelated; display: block }}
</style><body>
<h1>Krabbegang</h1>
<p>Eremittkrabbene detter ut av ei luke og går rett fram til noe stanser dem. De ser verken stup, vann eller feller. Du styrer ikke krabbene, men du kan gi dem evner. Få nok av dem hjem til hytta før tiden er ute.</p>
<div class="two">{shot("tittel", "Tittelbildet")}{shot("bro", "Stopp flokken, og bygg en bro")}</div>
<h2>Kom i gang</h2>
<p>Sett disketten i stasjon A og start TIKI-100. Spillet starter av seg selv. Trykk {key("MELLOMROM")} for å komme til menyen, velg med {key("PIL OPP")} og {key("PIL NED")}, og trykk {key("MELLOMROM")} igjen.</p>
<p>Fra KP/M starter du spillet ved å skrive <kbd>krabbe</kbd>. Disketten må ikke være skrivebeskyttet, for spillet lagrer hvilke brett du har klart. Lag gjerne en kopi og spill på den.</p>
<h2>Slik spiller du</h2>
<ul><li>Velg en evne med {key("1")}–{key("8")}.</li><li>Sett siktet på en krabbe med pilene, eller hopp til den med {key("TAB")}. Siktet blir hvitt når krabben kan få evnen.</li><li>Trykk {key("MELLOMROM")}. Tallet på knappen viser hvor mange du har igjen.</li></ul>
<h2>De åtte evnene</h2>
{table(("", "Evne", "Hva krabben gjør"), [(icon(i), f"<b>{i + 1} {n}</b>", t) for i, (n, t) in enumerate(SKILLS)])}
<p>En krabbe som arbeider, kan få en ny evne og bytter da arbeid. Samme krabbe kan ha både Klatre og Sveve.</p>
<h2>Tastene</h2>
{table(("Tast", "Hva den gjør"), KEYS)}
<h2>Panelet</h2>
<p>Øverst til venstre står evnen du har valgt, og hva krabben i siktet gjør. <b>UTE</b> er antall krabber på brettet, <b>HJEMME</b> hvor mange prosent som er reddet, <b>TEMPO</b> hvor fort de slippes ut, og <b>TID</b> hva du har igjen. Det lille feltet til høyre viser hvor høyt på brettet du ser.</p>
<div class="two">{shot("jungel", "Pilene viser hvor veggen kan bores")}{shot("brettvalg", "Gult er klart, hvitt åpent, grått låst")}</div>
<h2>Pass deg for</h2>
<ul><li><b>Lange fall.</b> Et fall på mer enn åtte ruter (en firedel av bredden på skjermen) er slutten, uten Sveve.</li>
<li><b>Vann og lava.</b> Ingen av krabbene kan svømme.</li><li><b>Feller.</b> En felle tar én krabbe og er så lukket et lite øyeblikk. De neste kan slippe forbi.</li>
<li><b>Stål.</b> De grå platene med nagler kan ikke graves eller sprenges. En evne du gir rett mot stål, er brukt opp.</li>
<li><b>Vegger med piler</b> kan bare bores og hakkes i den retningen pilene viser. De kan ikke graves rett ned, men de kan sprenges.</li></ul>
<h2>De 40 brettene</h2>
<p>Brettene ligger i fire grupper: <b>Lavvann</b> lærer deg evnene, i <b>Flo</b> må du kombinere dem, i <b>Storm</b> har du få til overs, og <b>Springflo</b> krever nesten alt riktig. Når du klarer et brett, åpnes det neste. Du kan alltid gå tilbake og bli bedre.</p>
<p><b>Tre råd:</b> Se deg om i pause før du begynner. Stopp flokken først, og la én krabbe gjøre arbeidet. Noen brett løses med tempoet alene.</p>
<h2>Hvis noe går galt</h2>
{table(("Melding", "Hva du gjør"), [("DISKFEIL", "Sett inn spilldisketten igjen, og trykk " + key("MELLOMROM") + ". Gjelder det KRABBE.SAV hver gang, er filen med resultatene ødelagt: trykk " + key("BRYT") + " og skriv <kbd>ERA KRABBE.SAV</kbd>. Da begynner du på nytt."), ("RESULTATET BLE IKKE LAGRET", "Disketten er full eller skrivebeskyttet. Spillet fortsetter, og resultatet skrives neste gang det kan lagres.")])}
<h2>I en emulator</h2>
<p>I MAME er {key("BRYT")} til vanlig Esc på PC-tastaturet. Diskettene leses i MAME 0.287 når stasjonen passer: <kbd>-fd1797:0 525ssdd</kbd> for 200 KB, <kbd>525dd</kbd> for 400 KB og <kbd>525qd</kbd> for 800 KB.</p>
</body></html>"""

if __name__ == "__main__":
    out = os.path.join(ROOT, "release", "Spilleveiledning.pdf"); os.makedirs(os.path.dirname(out), exist_ok=True)
    edge = next((e for e in EDGE if os.path.exists(e)), None)
    if not edge: raise SystemExit("Edge is needed to make the PDF")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        page = os.path.join(d, "guide.html"); open(page, "w", encoding="utf-8").write(HTML); new = os.path.join(d, "guide.pdf")
        subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={d}\\edge", f"--print-to-pdf={new}", "file:///" + page.replace("\\", "/")], capture_output=True, timeout=90)
        if not os.path.exists(new): raise SystemExit("no PDF was made")
        open(out, "wb").write(open(new, "rb").read())
    print(f"make-guide: {os.path.getsize(out) // 1024} KB")
