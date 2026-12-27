"""Verify exact locally witnessed FR acquisition and offline target EE projection."""
import argparse
import hashlib
import struct
from pathlib import Path
from xgba_tardis_shared_transition import stage, read_roster, native, global_ids
from xgba_tardis_fr_custody import validate_custody, ee_project

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Wrong reviewed private receipt")
    return raw

def verify(hns, fr_seed, fr, ee_seed, output):
    hns = checked(hns, "e4201dff9cc4727d5771d8407032c5f5e71d6145e99c8244432865464c2931f4")
    fr_seed = checked(fr_seed, "4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116")
    fr = checked(fr, "93a3e294d0a2d5621b8ff1c1605ba5426240fa7b678183702c9cdbb7d37a08d0")
    ee_seed = checked(ee_seed, "c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88")
    assert not read_roster(hns, "hns").party
    before, ledger = stage(None,"heart-soul","firered",1,hns,fr_seed)
    assert not read_roster(before,"fr").party
    g, s, _ = native(fr,"fr")
    party = read_roster(fr,"fr").party
    assert g == 2 and struct.unpack_from("<hhBB",fr,s[1]) == (20,14,3,0)
    assert len(party)==1 and party[0][84]==5 and struct.unpack_from("<HH",party[0],86)==(19,19)
    projected, ledger = stage(ledger, "firered", "emerald", 2, fr, ee_seed)
    identity, raw, _ = validate_custody(ledger["firered_custody"])
    assert raw==party[0] and len(global_ids(ledger))==1 and tuple(read_roster(projected,"ee").party)==(ee_project(raw),)
    assert hashlib.sha256(projected).hexdigest()=="8b0e8daaddf226440e96b6ea3d2f6145d32630d36a7c6fee42f2eba9fa4d96e8"
    with output.open("xb") as f: f.write(projected)
    print("PASS exact native Pallet acquired sole Lv5 Bulbasaur 19/19; independent offline EE projection, one canonical identity")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("hns","fr_seed","fr","ee_seed","output"): p.add_argument(k,type=Path)
    verify(**vars(p.parse_args()))
