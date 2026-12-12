#!/usr/bin/env python3
"""
ipt_lab.py - Déploiement et simulation de panne WAN pour le lab IP téléphonie multi-sites.

Par défaut : mode DRY-RUN (aucune connexion, affiche ce qui serait envoyé).
Connexion réelle uniquement avec --live.

Identifiants : variables d'environnement IPT_USER, IPT_PASS, IPT_SECRET (jamais dans le code).

Exemples :
    python ipt_lab.py deploy
    python ipt_lab.py fail
    python ipt_lab.py restore
    python ipt_lab.py status
    python ipt_lab.py demo
    python ipt_lab.py --live --hq-host 192.168.20.1 --br-host 192.168.40.1 demo
"""
import argparse
import os
import time
from pathlib import Path

CONFIG_DIR = Path(__file__).parent / "configs"

# Commandes de la panne : on coupe le lien série côté R-HQ uniquement.
FAIL_CMDS = ["interface serial 0/0/0", "shutdown"]
RESTORE_CMDS = ["interface serial 0/0/0", "no shutdown"]

STATUS_CMDS = {
    "R-HQ": [
        "show ip interface brief | include Serial0/0/0",
        "show ip ospf neighbor",
        "show ip route ospf",
        "show ephone",
    ],
    "R-BR": [
        "show ip interface brief | include Serial0/0/0",
        "show ip ospf neighbor",
        "show ip route ospf",
        "show ephone",
    ],
}


def load_commands(path: Path) -> list[str]:
    """Lit un fichier de config : ignore lignes vides et commentaires (!)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [l.rstrip() for l in lines if l.strip() and not l.strip().startswith("!")]


def device_params(host: str, device_type: str) -> dict:
    return {
        "device_type": device_type,
        "host": host,
        "username": os.environ.get("IPT_USER", "admin"),
        "password": os.environ.get("IPT_PASS", ""),
        "secret": os.environ.get("IPT_SECRET", ""),
    }


def connect(params: dict):
    from netmiko import ConnectHandler  # import tardif : le dry-run n'en a pas besoin

    conn = ConnectHandler(**params)
    if params.get("secret"):
        conn.enable()
    return conn


def push(name: str, cmds: list[str], live: bool, params: dict, save: bool = False):
    print(f"\n=== {name} : {len(cmds)} commande(s) de configuration ===")
    if not live:
        print("[DRY-RUN] commandes qui seraient envoyées :")
        for c in cmds:
            print(f"  {c}")
        if save:
            print("  [DRY-RUN] write memory")
        return
    conn = connect(params)
    try:
        print(conn.send_config_set(cmds))
        if save:
            print(conn.save_config())
    finally:
        conn.disconnect()


def show(name: str, cmds: list[str], live: bool, params: dict):
    print(f"\n=== {name} : vérifications ===")
    if not live:
        for c in cmds:
            print(f"[DRY-RUN] {name}# {c}")
        return
    conn = connect(params)
    try:
        for c in cmds:
            print(f"\n{name}# {c}")
            print(conn.send_command(c))
    finally:
        conn.disconnect()


def pause(msg: str, live: bool):
    if live:
        input(f"\n>>> {msg} puis appuie sur Entrée... ")
    else:
        print(f"\n[DRY-RUN][PAUSE] {msg}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["deploy", "fail", "restore", "status", "demo"])
    p.add_argument("--live", action="store_true", help="se connecte réellement (sinon dry-run)")
    p.add_argument("--save", action="store_true", help="write memory après deploy (jamais pendant la panne)")
    p.add_argument("--hq-host", default="192.168.20.1")
    p.add_argument("--br-host", default="192.168.40.1")
    p.add_argument("--device-type", default="cisco_ios_telnet",
                   help="cisco_ios_telnet (Packet Tracer) ou cisco_ios (SSH, vrai matériel)")
    a = p.parse_args()

    hq = device_params(a.hq_host, a.device_type)
    br = device_params(a.br_host, a.device_type)

    if a.action == "deploy":
        push("R-HQ", load_commands(CONFIG_DIR / "R-HQ_deploy.txt"), a.live, hq, a.save)
        push("R-BR", load_commands(CONFIG_DIR / "R-BR_deploy.txt"), a.live, br, a.save)
    elif a.action == "fail":
        push("R-HQ", FAIL_CMDS, a.live, hq)
    elif a.action == "restore":
        push("R-HQ", RESTORE_CMDS, a.live, hq)
    elif a.action == "status":
        show("R-HQ", STATUS_CMDS["R-HQ"], a.live, hq)
        show("R-BR", STATUS_CMDS["R-BR"], a.live, br)
    elif a.action == "demo":
        print("##### 1. Baseline #####")
        show("R-HQ", STATUS_CMDS["R-HQ"], a.live, hq)
        show("R-BR", STATUS_CMDS["R-BR"], a.live, br)
        print("\n##### 2. Panne : shutdown de Serial0/0/0 sur R-HQ #####")
        push("R-HQ", FAIL_CMDS, a.live, hq)
        if a.live:
            time.sleep(5)
        show("R-HQ", STATUS_CMDS["R-HQ"], a.live, hq)
        show("R-BR", STATUS_CMDS["R-BR"], a.live, br)
        pause("Teste : 1001->1002 et 4001->4002 réussissent, 1001->4001 échoue", a.live)
        print("\n##### 3. Rétablissement : no shutdown #####")
        push("R-HQ", RESTORE_CMDS, a.live, hq)
        if a.live:
            print("Attente de la convergence OSPF (40 s)...")
            time.sleep(40)
        show("R-HQ", STATUS_CMDS["R-HQ"], a.live, hq)
        show("R-BR", STATUS_CMDS["R-BR"], a.live, br)


if __name__ == "__main__":
    main()
