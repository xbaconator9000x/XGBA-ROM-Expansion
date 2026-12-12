"""Scoped three-original-Flash publication for the native campaign acceptance."""
from pathlib import Path
import fcntl
import json
import os
import re
from xgba_whole_rocket_transfer import digest, flash_bytes, flush_directory, durable_write

GAMES=("emerald","rocket","hns")


class Ledger:
    def __init__(self, root, hold):
        self.root=Path(root)
        self.hold=hold  # validated ABI for exactly one tracked native Potion.
        self.root.mkdir(parents=True,exist_ok=True)
        (self.root/"LOCK").touch(exist_ok=True)

    def _current(self):
        p=self.root/"CURRENT"
        if not p.exists():return None
        value=p.read_text().strip()
        if not re.fullmatch(r"[0-9a-f]{32}",value):
            raise ValueError("Invalid three-campaign receipt pointer")
        return value

    def _read(self, tag):
        generation=self.root/tag
        record=json.loads((generation/"accepted.json").read_text())
        if set(record["saves"])!=set(GAMES):
            raise ValueError("Receipt must reserve every whole campaign save")
        actual=self._load(generation)
        if {game:digest(value) for game,value in actual.items()}!=record["saves"]:
            raise ValueError("Committed Flash images differ from receipt")
        if self.owner(actual)!=record["owner"]:
            raise ValueError("Same authoritative Potion not preserved")
        return actual,record

    @staticmethod
    def _load(directory):
        return {game:flash_bytes(directory/(game+".private.sav")) for game in GAMES}

    def owner(self, saves):
        quantities={game:self.hold(game,saves[game]) for game in GAMES}
        if sorted(quantities.values())!=[0,0,1]:
            raise ValueError("The bounded transaction must conserve exactly one Potion across three full Flash saves")
        return next(g for g,n in quantities.items() if n)

    def current(self):
        with (self.root/"LOCK").open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_SH)
            tag=self._current()
            return (tag,*self._read(tag)) if tag else (None,None,None)

    def publish(self, prior, stage, expected_owner, saves, proof):
        if set(saves)!=set(GAMES) or self.owner(saves)!=expected_owner:
            raise ValueError("Incomplete or incoherent three-campaign generation")
        if {"initial":"emerald","forward":"rocket","onward":"hns","hns-story":"hns"}.get(stage)!=expected_owner:
            raise ValueError("Route stage and owner cannot be reordered")
        hashes={g:digest(saves[g]) for g in GAMES}
        tag=digest(json.dumps([prior,stage,hashes],sort_keys=True).encode())[:32]
        directory=self.root/tag
        with (self.root/"LOCK").open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if self._current()!=prior or bool(prior)!=(stage!="initial"):
                raise ValueError("Three-campaign base generation changed")
            if prior:
                before,previous=self._read(prior)
                expected_previous_game={"forward":"emerald","onward":"rocket","hns-story":"hns"}[stage]
                if previous["owner"]!=expected_previous_game:
                    raise ValueError("Wrong previous owner")
                for game in GAMES:
                    if game not in (expected_previous_game,expected_owner) and saves[game]!=before[game]:
                        raise ValueError("Inactive original campaign Flash changed")
            # Keep abandoned attempts for diagnosis but don't let an earlier
            # failed native validation prevent another identical attempt.
            if directory.exists():
                tag=digest(tag.encode()+os.urandom(16))[:32]
                directory=self.root/tag
            directory.mkdir(exist_ok=False)
            for game in GAMES:
                durable_write(directory/(game+".private.sav"),saves[game])
            proof(directory)
            if self._load(directory)!=saves:
                raise ValueError("Prepublish native probe modified staged authoritative bytes")
            durable_write(directory/"accepted.json",json.dumps({
                "previous":prior,"stage":stage,"owner":expected_owner,
                "saves":hashes,"global_quantity":1}).encode()+b"\n")
            flush_directory(directory)
            switch=self.root/(".CURRENT-"+tag)
            durable_write(switch,(tag+"\n").encode())
            os.replace(switch,self.root/"CURRENT")
            flush_directory(self.root)
        return tag
