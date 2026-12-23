"""Exact local binary migration of the three reviewed TARDIS map placements.

Source installers use the same coordinates. This migration avoids rebuilding
entire private cartridges and never embeds or redistributes donor artwork.
"""
import argparse, hashlib, struct
from pathlib import Path
PINS={
 "hns":"89f9b26c57bfa20efb5c739aa4fcc5ee9e1a12a5b99af97224ea7e12937ca1ed",
 "ee":"a8f3ed0efc1919fefec81477857ada52a9f84c024c64fcdebcd3fa449f79c40e",
 "fr":"886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f",
}
PLACEMENTS={"hns":(23,11),"ee":(2,16),"fr":(20,13)}
def digest(b):return hashlib.sha256(b).hexdigest()
def move(raw,mode):
 if mode not in PINS or digest(raw)!=PINS[mode]:raise ValueError("Wrong exact private source ROM")
 out=bytearray(raw)
 def change(at,old,new):
  if len(old)!=len(new) or raw[at:at+len(old)]!=old:raise ValueError("Reviewed anchor mismatch at "+hex(at))
  out[at:at+len(new)]=new
 def coords(at,old,new):
  change(at,struct.pack("<hh",*old),struct.pack("<hh",*new))
 if mode=="hns":
  coords(0x11a51d4+9*24+4,(23,13),PLACEMENTS[mode])
  # Shorter sequences terminate and preserve the original label addresses.
  change(0x38eb60,bytes.fromhex("0b0b080802fe"),bytes.fromhex("0b0b02fefefe"))
  change(0x38eb66,bytes.fromhex("0b0b08080b01fe"),bytes.fromhex("0b0b0b01fefefe"))
  change(0x38eb6d,bytes.fromhex("0b0b080b01fe"),bytes.fromhex("0b0b0b0901fe"))
  coords(0x38eb4d,(24,14),(24,12))
  # setobjectxyperm in the after-escort script; protect the command and local ID.
  needle=bytes.fromhex("630b0018000e00")
  at=raw.find(needle,0x38eaf9,0x38eb11)
  if at<0:raise ValueError("Missing Professor escort endpoint")
  change(at,needle,bytes.fromhex("630b0018000c00"))
 elif mode=="ee":coords(0xdf21b8-12,(9,8),PLACEMENTS[mode])
 elif mode=="fr":coords(0x5bc1ec-12,(10,9),PLACEMENTS[mode])
 return bytes(out)
if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=PINS);p.add_argument("rom",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
 b=move(a.rom.read_bytes(),a.mode)
 with a.output.open("xb") as f:f.write(b)
 print(digest(b))
