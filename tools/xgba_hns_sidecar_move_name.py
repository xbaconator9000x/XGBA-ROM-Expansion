"""Narrow H&S sidecar Startle name display repair; no native ID range expansion."""
import struct
from xgba_common_hns_spiritle_mount import HNS_SPIRITLE_MOUNT,require,digest,enc

TAIL=0x1f50000
TEXT=bytes.fromhex('10880400d4239b00984204d3104b984201d0104b1847104b1847c04618880100d4239b00984204d3094b984201d00b4b18470b4b1847c046538889008b4204d30348834201d00748004707480047c046a703000069d908088fd9080819d0080841d0080809cb080833cb0808')
SITES=(
 (0x8d95c,'d42310889b000400984212d3',3,0,0x8dac4,0x8dad0),
 (0x8d00c,'1888d42301009b00984213d3',2,28,0x8d1e4,0x8d1f0),
 (0x8cb00,'538889008b4214d3',0,56,0x8ce1c,0x8ce28),
)

def materialize_name_repair(rom):
    require(digest(rom)==HNS_SPIRITLE_MOUNT,'exact reviewed H&S Spiritle mount required')
    require(rom[TAIL:TAIL+256]==b'\xff'*256,'move display tail not empty')
    out=bytearray(rom)
    for site,prior,reg,off,bound,table in SITES:
        old=bytes.fromhex(prior)
        require(rom[site:site+len(old)]==old and struct.unpack_from('<I',rom,bound)[0]==935
                and struct.unpack_from('<I',rom,table)[0]==0x09f21f78,'native display guard/table differs')
        patch=struct.pack('<HHI',0x4800|(reg<<8),0x4700|(reg<<3),0x08000001+TAIL+off)
        out[site:site+len(old)]=patch+b'\xc0\x46'*((len(old)-8)//2)
    # The reviewed name pointer is exact and within the private mounted arena.
    ptr=0x09f21f54
    row=0x1f21f78+935*68
    require(struct.unpack_from('<I',rom,row)[0]==ptr and rom[ptr-0x08000000:ptr-0x08000000+8]==enc('STARTLE') and len(enc('STARTLE'))==8,'reviewed Startle name differs')
    out[TAIL:TAIL+len(TEXT)]=TEXT
    return bytes(out)

NAME_MOUNT='85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f'
