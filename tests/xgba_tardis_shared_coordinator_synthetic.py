"""Original ARM guest route diagnostics for actual modified mGBA + shared hook.

Synthetic layout fixtures and ARM code only, not retail gameplay acceptance.
Usage: ARM_BIN COMPILER_WRAPPER NEW_OUTPUT_DIR.
"""
import argparse, hashlib, re, subprocess, sys
from pathlib import Path
from test_xgba_tardis_shared_transition import base
from xgba_tardis_hoenn_roster import read_roster,write_roster,fictional_roster
from xgba_tardis_shared_transition import stage,digest
from xgba_tardis_coordinator_replay import Driver,check
p=argparse.ArgumentParser()
for name in ('arm_bin','compiler_wrapper','output'):p.add_argument(name,type=Path)
a=p.parse_args();d=a.output.resolve();d.mkdir()
root=Path(__file__).resolve().parents[1]
orig=(root/'integration/mgba/xgba_tardis_coordinator.c').read_text()
h=base('hns',items=((28,1),),machines=((605,1),(632,1),(689,1)))
h=write_roster(h,'hns',read_roster(h,'hns'),fictional_roster(read_roster(h,'hns')))
e=base('ee',False,machines=((689,1),))
projected,doc=stage(None,'heart-soul','emerald',1,h,e)
returned,doc=stage(doc,'emerald','heart-soul',2,projected,h)
cfg=[]
for name,target,color,save in (('heart-soul',2,0x7c00,h),('emerald',7,0x03e0,e)):
    asm=d/(name+'.s');obj=d/(name+'.o');blob=d/(name+'.bin');rom=d/(name+'.gba');flash=d/(name+'.sav')
    asm.write_text(f"""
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
 bne again
 ldr r0,[r5]
 ldr r1,=0x54415244
 cmp r0,r1
 bne again
 ldr r0,[r5,#4]
 cmp r0,#1
 bne again
 mov r2,#{target}
 str r2,[r5,#12]
 mov r3,#1
 str r3,[r5,#16]
release:
 ldrh r0,[r4]
 tst r0,#1
 beq release
 b again
.ltorg
""")
    subprocess.run([a.arm_bin/'arm-none-eabi-as','-mcpu=arm7tdmi','-o',obj,asm],check=True)
    subprocess.run([a.arm_bin/'arm-none-eabi-objcopy','-O','binary','-j','.text',obj,blob],check=True)
    b=bytearray(blob.read_bytes());b[0xa0:0xac]=b'XGBADIAG    ';b[0xac:0xb0]=b'TST1';b[0xb2]=0x96;b[0xbd]=(-0x19-sum(b[0xa0:0xbd]))&255
    with rom.open('wb') as f:
        f.write(b);f.seek(0x1000);f.write(b'FLASH1M_V103\0');f.truncate(32<<20)
    flash.write_bytes(save)
    orig,n=re.subn(r'("'+name+r'",)"[0-9a-f]{64}","[0-9a-f]{64}"',fr'\1"{digest(rom.read_bytes())}","{digest(save)}"',orig)
    check(n==1,'same profile source')
    cfg.append(f'{name}\t{rom}\t{flash}\n')
manifest=d/'manifest.tsv';manifest.write_text(''.join(cfg))
c=d/'coordinator.c';c.write_text(orig);bin=d/'coordinator'
subprocess.run([a.compiler_wrapper.resolve(),c,bin],check=True)
cmd=[bin,'--shared-saved',manifest,'heart-soul',root/'tools/xgba_tardis_shared_transition.py']
def run(allow):
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as process:
        try:
            dr=Driver(process,d);dr.step('-',40)
            if allow:
                _,_,rows,_=dr.cmd('checkpoint');check(any(x.startswith('CHECKPOINT') for x in rows),'source native Flash')
            active,g,rows,_=dr.step('A',100)
            if not allow:
                check((active,g)==('heart-soul',1) and any(x.startswith('SHARED REFUSED') for x in rows),'uncheckpointed route refused')
            else:
                check((active,g)==('emerald',2) and any(x.startswith('SHARED COMMIT') for x in rows),'authenticated native projection')
                dr.step('-',40);check(dr.digest('emerald').endswith('flash='+digest(projected)),'projected Flash exact')
                _,_,rows,_=dr.cmd('checkpoint');check(any(x.startswith('CHECKPOINT') for x in rows),'destination native Flash')
                active,g,rows,_=dr.step('A',100)
                check((active,g)==('heart-soul',3) and any(x.startswith('SHARED COMMIT') for x in rows),'authenticated return')
                dr.step('-',40);check(dr.digest('heart-soul').endswith('flash='+digest(returned)),'returned Flash exact')
            process.stdin.write('quit\n');process.stdin.flush();check(process.wait(timeout=5)==0,'clean close')
        except BaseException:process.kill();raise
run(False);run(True)
check((d/'heart-soul.sav').read_bytes()==h and (d/'emerald.sav').read_bytes()==e,'original Flash unchanged')
print('PASS_AUTHENTICATED_SYNTHETIC_SHARED_COORDINATOR checkpoint_refusal=1 outbound=2 return=7 owner_generation=3 exact_native_flash=1')
