#!/usr/bin/env python3
"""
Dagelijkse mailmeldingen. Draait in GitHub Actions (.github/workflows/meldingen.yml), gestart door de geplande taak.
De ontvangers komen uit de database van het dashboard en worden als invoer meegegeven; ze worden niet bewaard
in de repository. Mailserver via secrets: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, MAIL_VAN.

    python3 meldingen.py                  # invoer uit het GitHub-event
    python3 meldingen.py --proef map/     # schrijf de mails als .html in plaats van te versturen
"""
import datetime as dt
import html
import json
import os
import re
import smtplib
import ssl
import sys
import time
import urllib.request
from email.headerregistry import Address
from email.message import EmailMessage

BASIS = os.path.dirname(os.path.abspath(__file__))
SITE = "https://ezravanharen-cmd.github.io/tender-monitor/"
MAX_ITEMS = 100
MAIL_RE = re.compile(r'^[^\s@<>,;"]+@[^\s@<>,;"]+\.[^\s@<>,;".]{2,}$')
LAND = {"BEL": "BE", "NLD": "NL", "LUX": "LU", "FRA": "FR"}
PROFIEL_FR = {"transactioneel_drukwerk": "Impression transactionnelle & courrier hybride", "postdiensten": "Services postaux",
              "betalingen_incasso": "Paiements & recouvrement", "algemeen_drukwerk": "Impression générale",
              "it_diensten": "Services informatiques", "consultancy": "Conseil", "ux_design": "Expérience utilisateur & design",
              "ai": "Intelligence artificielle", "eenmalige_levering": "Fourniture ponctuelle", "niet_gegund": "Non attribué"}
T = {
    "nl": {"onderwerp": lambda n: "Aanbestedingen: %s" % ("geen nieuwe publicaties" if not n else "%d nieuwe publicatie%s" % (n, "" if n == 1 else "s")),
           "geen": "Vandaag zijn er geen nieuwe publicaties voor je categorieën en landen.",
           "kop": lambda n: "%d nieuwe publicatie%s" % (n, "" if n == 1 else "s"), "deadline": "Deadline", "geen_deadline": "Geen deadline",
           "markt": "Marktbevraging / vooraankondiging", "meer": lambda n: "En nog %d andere. Bekijk ze in het dashboard." % n,
           "dash": "Dashboard openen", "bron": lambda b: "Niet bereikbaar bij de laatste run: %s. Daar kunnen publicaties ontbreken." % b,
           "voet": "Je krijgt deze mail omdat je als ontvanger bent toegevoegd aan de Adjudica Aanbestedingsmonitor. Wil je iets wijzigen of uitschrijven? Vraag het aan de beheerder."},
    "fr": {"onderwerp": lambda n: "Marchés publics : %s" % ("aucun nouvel avis" if not n else "%d %s" % (n, "nouvel avis" if n == 1 else "nouveaux avis")),
           "geen": "Aucun nouvel avis aujourd'hui pour vos catégories et pays.",
           "kop": lambda n: "%d %s" % (n, "nouvel avis" if n == 1 else "nouveaux avis"), "deadline": "Date limite", "geen_deadline": "Pas de date limite",
           "markt": "Consultation du marché / préinformation", "meer": lambda n: "Et %d autres avis à consulter dans le tableau de bord." % n,
           "dash": "Ouvrir le tableau de bord", "bron": lambda b: "Source inaccessible lors de la dernière mise à jour : %s. Des avis peuvent manquer." % b,
           "voet": "Vous recevez cet e-mail car vous avez été ajouté comme destinataire de la veille Adjudica. Pour modifier vos préférences ou vous désinscrire, contactez l'administrateur."},
}


def kies_items(data, ontvanger, sinds):
    """Nieuwe, nog lopende publicaties voor deze ontvanger, gegroepeerd per gekozen categorie."""
    vandaag = dt.date.today().isoformat()
    landen, gekozen = set(ontvanger.get("landen") or []), set(ontvanger.get("profielen") or [])
    groepen = {p["id"]: [] for p in data["profielen"] if p["id"] in gekozen}
    for r in data["items"]:
        nieuw = r["eerst_gezien"] > sinds if sinds else r["eerst_gezien"] == data["run"]["tijdstip"]
        if not nieuw or r.get("dubbel_van") or r["land"] not in landen:
            continue
        if r["soort"] != "resultaat" and r["deadline"] and r["deadline"] < vandaag:
            continue
        eerste = next((p for p in groepen if p in r["profielen"]), None)
        if eerste:
            groepen[eerste].append(r)
    for rijen in groepen.values():
        rijen.sort(key=lambda r: r["deadline"] or "9999")
    return {k: v for k, v in groepen.items() if v}


def datum(s):
    return "%s.%s.%s" % (s[8:10], s[5:7], s[:4])


def maak_mail(data, ontvanger, sinds, site):
    taal = "fr" if ontvanger.get("taal") == "fr" else "nl"
    t, e = T[taal], html.escape
    groepen = kies_items(data, ontvanger, sinds)
    n = sum(len(v) for v in groepen.values())
    namen = {p["id"]: PROFIEL_FR.get(p["id"], p["naam"]) if taal == "fr" else p["naam"] for p in data["profielen"]}
    h, tekst, over = [], [], MAX_ITEMS
    for pid, rijen in groepen.items():
        if over <= 0:
            break
        h.append('<h2 style="font-size:17px;margin:28px 0 4px;color:#1A5B47">%s (%d)</h2>' % (e(namen[pid]), len(rijen)))
        tekst.append("\n%s (%d)" % (namen[pid], len(rijen)))
        for r in rijen[:over]:
            titel = r["titel"] or r["koper"] or r["id"]
            info = [LAND.get(r["land"], r["land"]), r["koper"], r["bron"]]
            if r["soort"] == "vooraankondiging":
                info.append(t["markt"])
            if r["niet_gegund"]:
                info.append(r["reden_niet_gegund"] if taal == "nl" else PROFIEL_FR["niet_gegund"])
            else:
                info.append("%s %s" % (t["deadline"], datum(r["deadline"])) if r["deadline"] else t["geen_deadline"])
            info = " · ".join(x for x in info if x)
            url = r["url"] if r["url"].startswith("https://") else ""
            link = '<a href="%s" style="color:#0F1D26;font-weight:600">%s</a>' % (e(url, True), e(titel)) if url else "<b>%s</b>" % e(titel)
            h.append('<div style="padding:10px 0;border-bottom:1px solid #D2D8CF">%s<div style="font-size:14px;color:#56636B;margin-top:3px">%s</div></div>' % (link, e(info)))
            tekst.append("- %s\n  %s\n  %s" % (titel, info, url))
        over -= len(rijen)
    if n > MAX_ITEMS:
        h.append('<p style="margin:16px 0 0">%s</p>' % e(t["meer"](n - MAX_ITEMS)))
        tekst.append("\n" + t["meer"](n - MAX_ITEMS))
    fout = [k for k, v in data["run"].get("bronnen", {}).items() if not v.get("ok")]
    waarsch = t["bron"](", ".join(fout)) if fout else ""
    kop = t["kop"](n) if n else t["geen"]
    lijf = ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>'
            '<body style="margin:0;background:#E9ECE6;font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.45;color:#0F1D26">'
            '<div style="max-width:640px;margin:0 auto;background:#F8F9F6;padding:24px"><div style="font-size:20px;font-weight:700">Adjudica.</div>'
            '<h1 style="font-size:%s;margin:18px 0 0;line-height:1.25">%s</h1>%s%s%s'
            '<p style="font-size:13px;color:#56636B;margin:28px 0 0">%s</p></div></body></html>') % (
        taal, "24px" if n else "18px", e(kop),
        '<p style="background:#F6E9D7;color:#9A4A0B;padding:10px 12px;margin:16px 0 0;font-size:14px">%s</p>' % e(waarsch) if waarsch else "",
        "".join(h),
        '<p style="margin:26px 0 0"><a href="%s" style="background:#1A5B47;color:#ffffff;text-decoration:none;font-weight:600;padding:12px 18px;display:inline-block">%s</a></p>' % (e(site, True), e(t["dash"])) if site else "",
        e(t["voet"]))
    plat = "\n".join(x for x in [kop, waarsch] + tekst + [("\n%s: %s" % (t["dash"], site)) if site else "", "\n" + t["voet"]] if x)
    return n, t["onderwerp"](n), plat, lijf


def verbind():
    host, poort = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 587)
    ctx = ssl.create_default_context()
    if poort == 465:
        s = smtplib.SMTP_SSL(host, poort, timeout=60, context=ctx)
    else:
        s = smtplib.SMTP(host, poort, timeout=60)
        s.starttls(context=ctx)
    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
    return s


def main():
    proef = sys.argv[sys.argv.index("--proef") + 1] if "--proef" in sys.argv else None
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        invoer = json.load(f).get("inputs") or {}
    ontvangers = [o for o in json.loads(invoer.get("ontvangers") or "[]") if o.get("actief", True)]
    sinds = invoer.get("sinds") or ""
    with open(os.path.join(BASIS, "output", "data.json"), encoding="utf-8") as f:
        data = json.load(f)
    if not proef:
        mist = [k for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "MAIL_VAN") if not os.environ.get(k)]
        if mist:
            print("::error::Mailserver nog niet ingesteld. Ontbrekende secrets: " + ", ".join(mist))
            return 2
    try:
        urllib.request.urlopen(SITE, timeout=20).close()
        site = SITE
    except Exception:  # noqa
        site = ""
    verstuurd = mislukt = overgeslagen = 0
    for i, o in enumerate(ontvangers, 1):
        adres = str(o.get("email") or "").strip()
        if not MAIL_RE.match(adres):
            print("::warning::Ontvanger %d: ongeldig e-mailadres" % i)
            mislukt += 1
            continue
        n, onderwerp, plat, lijf = maak_mail(data, o, sinds, site)
        if not n and not o.get("leeg_ook", True):
            overgeslagen += 1
            continue
        if proef:
            with open(os.path.join(proef, "mail%d.html" % i), "w", encoding="utf-8") as f:
                f.write(lijf)
            print(i, n, onderwerp)
            verstuurd += 1
            continue
        for poging in range(3):
            try:
                m = EmailMessage()
                m["Subject"], m["From"] = onderwerp, os.environ["MAIL_VAN"].strip()
                user, _, domein = adres.rpartition("@")
                m["To"] = Address(re.sub(r"[\r\n]+", " ", str(o.get("naam") or "")), user, domein)
                m.set_content(plat)
                m.add_alternative(lijf, subtype="html")
                with verbind() as s:
                    s.send_message(m)
                verstuurd += 1
                break
            except Exception as ex:  # noqa
                if poging == 2:
                    print("::warning::Ontvanger %d: versturen mislukt (%s)" % (i, type(ex).__name__))
                    mislukt += 1
                else:
                    time.sleep(10)
    print("Verstuurd: %d, zonder nieuws overgeslagen: %d, mislukt: %d" % (verstuurd, overgeslagen, mislukt))
    return 1 if mislukt and not verstuurd else 0


if __name__ == "__main__":
    sys.exit(main())
