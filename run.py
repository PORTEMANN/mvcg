#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run.py — point d'entrée de rejou de MVC-G (Machine I)
========================================================
Le certificat d'etalonnage (MVC-G-machine-I.pdf, §5) promet :
    python run.py --fibre <nom>

Rejou honnete : deux statuts possibles par cas —
  rejouable  : le calcul est relance en direct et compare au journal ;
  archive    : le verdict est consigne (empreinte au registre) mais la
               re-execution n'est pas offerte en une commande ; le pointer
               vers la campagne d'origine est donne. Jamais de couverture
               inventee.

Usage :
    python run.py --liste              # carte des fibres et statuts
    python run.py --fibre koide        # rejou direct : rapport de Koide (PDG-2024 gelé)
    python run.py --audit              # tueurs I-G1 / I-G2 (dispatch vers python -m mvcg audit)
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
SRC = RACINE / "src"

sys.path.insert(0, str(SRC))

FIBRES = {
    "koide": {
        "statut": "rejouable",
        "titre": "Rapport de Koide des leptons chargés (loi empirique Q = 2/3)",
        "fonction": "mvcg.loi_harmonique.lh_koide_q",
        "journal": "S+ à 9,2·10⁻⁵ θ (PDG-2024 gelé), puis RÉVOQUÉ — rétrogradé CSi "
                   "par l'audit de densité (machine sœur, chantier D1). "
                   "La révocation est l'artefact ; le recompute en est la matière.",
    },
    "charges-quarks": {
        "statut": "archive",
        "titre": "Charges électriques des quarks × règle KO-6 (NQ, S+ à 0 θ)",
        "journal": "S+ exact (0 θ) — campagne NQ du 30.09.2026 ; la règle et le "
                   "verdict sont consignes au registre, la re-execution relève "
                   "de la campagne d'origine.",
    },
    "w-de": {
        "statut": "archive",
        "titre": "Équation d'état de l'énergie noire × DESI DR2 (2 P, 1 S⁻, 1 borne)",
        "journal": "Verdicts consignes avec les quatre fabrications (wde_*.json, "
                   "empreintes au registre). Donnees DESI figees dans le depot.",
    },
}


def rejou_koide():
    print("== REJOU koide — rapport des leptons chargés ==")
    from mvcg.loi_harmonique import lh_koide_q
    q, extra = lh_koide_q()
    delta = extra["delta"]
    print(f"   Q recompute   = {q:.12f}")
    print(f"   Q reference   = 2/3")
    print(f"   delta relatif = {delta:.3e}")
    print(f"   table         = {extra['table']} (sha256 consigne : "
          f"{extra['table_sha256'][:16]}…)")
    attendu = 9.2e-6
    ok = abs(delta - attendu) / attendu <= 0.05
    print(f"   ecart vs journal ({attendu:.1e}) : {'OK' if ok else 'DIVERGENCE'}")
    print("   VERDICT CONSIGNE : S+ (9,2·10⁻⁵ θ) — puis RÉVOQUÉ, CSi (audit de "
          "densité). Un rejou conforme ne réinstaure pas le verdict : il confirme "
          "la matière du recompute.")
    print(f"VERDICT DU REJOU : {'CONFORME au journal' if ok else 'INCIDENT — signaler'}")
    return 0 if ok else 1


def audit():
    print("== AUDIT — tueurs I-G1 / I-G2 (dispatch vers python -m mvcg audit) ==")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC)
    return subprocess.call(
        [sys.executable, "-m", "mvcg", "--root", str(RACINE / "examples" / "registre"),
         "--offline", "audit"], env=env, cwd=str(RACINE))


def registre():
    print("== REJOU DU REGISTRE — 16 contacts scellés (examples/registre) ==")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC)
    return subprocess.call(
        [sys.executable, "-m", "mvcg", "--root", str(RACINE / "examples" / "registre"),
         "--offline", "registers"], env=env, cwd=str(RACINE))


def liste():
    print("REJOU DE MVC-G — carte des fibres\n")
    for nom, f in FIBRES.items():
        print(f"  {nom:16s} [{f['statut']:9s}] {f['titre']}")
        print(f"                   {f['journal']}")
    print("\nAutres accès réels de l'instrument :")
    print("  python -m mvcg --help   (PYTHONPATH=src — protocole complet)")
    print("  python run.py --audit   (tueurs I-G1 / I-G2)")


def main():
    p = argparse.ArgumentParser(prog="run.py", description="Rejou de MVC-G")
    p.add_argument("--liste", action="store_true", help="carte des fibres")
    p.add_argument("--fibre", choices=list(FIBRES.keys()), help="fibre à rejouer")
    p.add_argument("--audit", action="store_true", help="tueurs I-G1 / I-G2")
    p.add_argument("--registre", action="store_true",
                   help="rejou du registre scellé (16 contacts, README §rejou)")
    args = p.parse_args()
    if args.audit:
        return audit()
    if args.registre:
        return registre()
    if args.fibre:
        if FIBRES[args.fibre]["statut"] != "rejouable":
            print(f"La fibre « {args.fibre} » est consignée en archive "
                  f"(pas de re-execution en une commande). Voir --liste.")
            return 2
        return rejou_koide()
    liste()
    return 0


if __name__ == "__main__":
    sys.exit(main())
