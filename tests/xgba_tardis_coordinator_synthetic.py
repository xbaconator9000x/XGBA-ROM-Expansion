"""Prove routing in the native core with three original ARM diagnostic guests.

Usage: script ARM_BIN COMPILER_WRAPPER NEW_SCRATCH_DIR
Compiler wrapper receives: path-to-derived-C-source path-to-new-executable.
It must link this coordinator against the same patched core as native probes.
Only generated synthetic inputs are used. The checked-in production profile
table is never modified or compiled with non-reviewed pins.
"""
from pathlib import Path
import argparse, hashlib, re, subprocess
parser=argparse.ArgumentParser(description=__doc__)
for name in ("arm_bin","compiler_wrapper","output"):
    parser.add_argument(name,type=Path)
args=parser.parse_args()
t=args.arm_bin.resolve()
d=args.output.resolve()
d.mkdir()
orig=(Path(__file__).resolve().parents[1]/"integration/mgba/xgba_tardis_coordinator.c").read_text()
a=d/"diag.s"
obj=d/"diag.o"
blob=d/"diag.bin"
save=d/"clean.sav"
save.write_bytes(b"\xff"*(128<<10))
flash=hashlib.sha256(save.read_bytes()).hexdigest()
cfg=[]
for name,target,color in (("ghost-grey",6,0x7c00),("radical-red",4,0x03e0),("unbound",3,0x001f)):
    a.write_text(f"""
.syntax unified
.arm
.section .text
.global _start
_start: b boot
.space 0xbc
boot:
 ldr r0, =0x04000000
 mov r1, #0
 strh r1, [r0]
 ldr r0, =0x05000000
 ldr r1, ={color}
 strh r1, [r0]
 ldr r4, =0x04000130
 ldr r5, =0x04ff8040
again:
 ldrh r0,[r4]
 tst r0,#1
 moveq r2,#{target}
 beq request
 tst r0,#2
 moveq r2,#1
 bne again
request:
 ldr r0,[r5]
 ldr r1,=0x54415244
 cmp r0,r1
 bne again
 ldr r0,[r5,#4]
 cmp r0,#1
 bne again
 str r2,[r5,#12]
 mov r3,#1
 str r3,[r5,#16]
release:
 ldrh r0,[r4]
 and r0,r0,#3
 cmp r0,#3
 bne release
 b again
.ltorg
""")
    subprocess.run([t/"arm-none-eabi-as","-mcpu=arm7tdmi","-o",obj,a],check=True)
    subprocess.run([t/"arm-none-eabi-objcopy","-O","binary","-j",".text",obj,blob],check=True)
    p=d/(name+".gba")
    b=bytearray(blob.read_bytes())
    b[0xa0:0xac]=b"XGBADIAG    "
    b[0xac:0xb0]=b"TST1"
    b[0xb2]=0x96
    b[0xbd]=(-0x19-sum(b[0xa0:0xbd]))&255
    with p.open("wb") as f:
        f.write(b)
        f.truncate(32<<20)
    with p.open("rb") as f:
        romsha=hashlib.file_digest(f,"sha256").hexdigest()
    orig,n=re.subn(r'("'+name+r'",)"[0-9a-f]{64}","[0-9a-f]{64}"',fr'\1"{romsha}","{flash}"',orig)
    assert n==1
    cfg.append(f"{name}\t{p}\t{save}\n")
m=d/"guest-diagnostics.tsv";m.write_text("".join(cfg))
source=d/"generated-diagnostic-coordinator.c";source.write_text(orig)
binary=d/"synthetic-coordinator"
subprocess.run([args.compiler_wrapper.resolve(),source,binary],check=True)
commands="step - 15\nstep B 8\nstatus\nstep - 15\nstep A 1000\ndigest ghost-grey\nstep - 10\nstep A 1000\ndigest radical-red\nstep - 10\nstep A 1000\ndigest ghost-grey\ndigest radical-red\nquit\n"
r=subprocess.run([binary,"--local-only",m,"ghost-grey"],input=commands,text=True,capture_output=True,timeout=30)
print(r.stdout);print(r.stderr)
assert r.returncode==0
assert "STATUS ghost-grey generation=1" in r.stdout
lines=r.stdout.splitlines()
transfers=[l.split()[1:4] for l in lines if l.startswith("TRANSFER")]
assert transfers==[["ghost-grey","radical-red","generation=1"],["radical-red","unbound","generation=2"],["unbound","ghost-grey","generation=3"]],transfers
for name in ("ghost-grey","radical-red"):
    vals=[line for line in lines if line.startswith("DIGEST "+name+" ")]
    assert len(vals)==2 and vals[0]==vals[1],vals
assert hashlib.sha256(save.read_bytes()).hexdigest()==flash
print("PASS_SYNTHETIC_MGBA_COORDINATOR three_routes=1 no_input_spill=1 unarmed_refusal=1 exact_dormant_state=1 save_unchanged=1")
