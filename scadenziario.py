#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import date, time
from uuid import uuid4


def data_valida(value):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("usare una data valida nel formato AAAA-MM-GG")
    return value


def ora_valida(value):
    try:
        if not re.fullmatch(r"\d{2}:\d{2}", value):
            raise ValueError
        time.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("usare un'ora valida nel formato HH:MM")
    return value


def descrizione_valida(value):
    if not value.strip():
        raise argparse.ArgumentTypeError("la descrizione non può essere vuota")
    return value


def carica(percorso):
    try:
        with percorso.open(encoding="utf-8") as file:
            voci = json.load(file)
    except FileNotFoundError:
        return []
    if not isinstance(voci, list) or any(
        not isinstance(voce, dict)
        or not all(isinstance(voce.get(k), str) for k in ("id", "tipo", "data", "descrizione"))
        or voce["tipo"] not in ("ricetta", "appuntamento")
        or (voce["tipo"] == "appuntamento" and not isinstance(voce.get("ora"), str))
        for voce in voci
    ):
        raise ValueError("formato dell'archivio non valido")
    return voci


def salva(percorso, voci):
    nome_temporaneo = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=percorso.parent, delete=False
        ) as file:
            nome_temporaneo = file.name
            json.dump(voci, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(nome_temporaneo, percorso)
    finally:
        if nome_temporaneo and os.path.exists(nome_temporaneo):
            os.unlink(nome_temporaneo)


def parser_argomenti():
    parser = argparse.ArgumentParser(description="Gestisce ricette e appuntamenti ambulatoriali.")
    parser.add_argument(
        "--archivio", type=Path, default=Path.home() / ".scadenziario_medicine.json",
        help="percorso dell'archivio JSON",
    )
    comandi = parser.add_subparsers(dest="comando", required=True)

    aggiungi = comandi.add_parser("aggiungi", help="aggiunge una voce")
    aggiungi.add_argument("tipo", choices=("ricetta", "appuntamento"))
    aggiungi.add_argument("data", type=data_valida, help="scadenza o data dell'appuntamento (AAAA-MM-GG)")
    aggiungi.add_argument("descrizione", type=descrizione_valida)
    aggiungi.add_argument("--ora", type=ora_valida, help="ora dell'appuntamento (HH:MM)")

    elenco = comandi.add_parser("elenca", help="elenca le voci in ordine di data")
    elenco.add_argument("--tipo", choices=("ricetta", "appuntamento"))

    modifica = comandi.add_parser("modifica", help="modifica una voce")
    modifica.add_argument("id", help="ID della voce")
    modifica.add_argument("--data", type=data_valida)
    modifica.add_argument("--descrizione", type=descrizione_valida)
    modifica.add_argument("--ora", type=ora_valida)

    elimina = comandi.add_parser("elimina", help="elimina una voce")
    elimina.add_argument("id", help="ID della voce")
    return parser


def main(argv=None):
    parser = parser_argomenti()
    args = parser.parse_args(argv)
    try:
        voci = carica(args.archivio)
        if args.comando == "aggiungi":
            if args.tipo == "appuntamento" and args.ora is None:
                parser.error("un appuntamento richiede --ora")
            if args.tipo == "ricetta" and args.ora is not None:
                parser.error("--ora è disponibile solo per gli appuntamenti")
            voce = {
                "id": uuid4().hex, "tipo": args.tipo, "data": args.data,
                "descrizione": args.descrizione,
            }
            if args.ora is not None:
                voce["ora"] = args.ora
            voci.append(voce)
            salva(args.archivio, voci)
            print(f"Voce aggiunta: {voce['id']}")
        elif args.comando == "elenca":
            for voce in sorted(voci, key=lambda v: (v["data"], v.get("ora", ""), v["id"])):
                if args.tipo is None or voce["tipo"] == args.tipo:
                    ora = f" {voce['ora']}" if voce["tipo"] == "appuntamento" else ""
                    print(f"{voce['id']} | {voce['tipo']} | {voce['data']}{ora} | {voce['descrizione']}")
        else:
            voce = next((v for v in voci if v["id"] == args.id), None)
            if voce is None:
                parser.error("ID non trovato")
            if args.comando == "elimina":
                voci.remove(voce)
                messaggio = "Voce eliminata"
            else:
                if args.data is None and args.descrizione is None and args.ora is None:
                    parser.error("specificare almeno un campo da modificare")
                if args.ora is not None and voce["tipo"] != "appuntamento":
                    parser.error("--ora è disponibile solo per gli appuntamenti")
                for campo in ("data", "descrizione", "ora"):
                    valore = getattr(args, campo)
                    if valore is not None:
                        voce[campo] = valore
                messaggio = "Voce modificata"
            salva(args.archivio, voci)
            print(messaggio)
    except (OSError, ValueError) as errore:
        parser.exit(1, f"Errore archivio: {errore}\n")


if __name__ == "__main__":
    main()
