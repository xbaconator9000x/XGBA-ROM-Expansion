"""Recover exactly the last committed native Fly pair; ignore abandoned staging."""
import argparse
from pathlib import Path
import fcntl
import json
import re

from xgba_whole_rocket_transfer import digest, flash_bytes, section


def recover(root):
    with (root/"LOCK").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_SH)
        token=(root/"CURRENT").read_text().strip()
        if not re.fullmatch(r"[0-9a-f]{32}",token):
            raise ValueError("Invalid transfer generation pointer")
        row=root/token
        receipt=json.loads((row/"accepted.json").read_text())
        returning="from" in receipt
        names=("source.return","rocket.return") if returning else ("source.after","rocket.native-resaved")
        se,rt=(row/(name+".private.sav") for name in names)
        source,rocket=flash_bytes(se),flash_bytes(rt)
        if receipt.get("source_after")!=digest(source) or receipt.get("rocket_after")!=digest(rocket):
            raise ValueError("Committed receipt and both Flash digests must match")
        quantities=section(source,False)[3],section(rocket,True)[3]
        if quantities!=((1,0) if returning else (0,1)) or receipt.get("global_quantity")!=1:
            raise ValueError("Incoherent committed Potion ownership")
        return se,rt,quantities


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    args=p.parse_args()
    source,rocket,quantities=recover(args.root)
    print(json.dumps(dict(source=str(source),rocket=str(rocket),quantities=quantities)))


if __name__=="__main__":
    main()
