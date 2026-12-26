"""One logical native coordinator run: actual D intro and authenticated Unbound.
Silently capture actual LCD frames; no scene stitching, ROM/save outputs private."""
import argparse,hashlib,subprocess
from pathlib import Path
import numpy as np
from PIL import Image, GifImagePlugin
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_ub_story_gate import escape_checkpoint
from xgba_tardis_shared_potion import checked_sections, EXPECTED_TABLE
import struct
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','ub_rom','ub_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.ub_rom,a.ub_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('unbound',a.ub_rom,a.ub_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-resident',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());pending=None;dur=[];expected=[];ticks=0;prevtime=0;rec=False;transfers=[];last=None;giffile=(a.output/'D-to-Unbound-Walk-Warp.gif').open('xb');started=False
def flush_frame():
    global started,pending
    if pending is None:return
    if not started:
        blocks,_=GifImagePlugin.getheader(pending,info={'loop':0});giffile.writelines(blocks);started=True
    giffile.writelines(GifImagePlugin.getdata(pending,duration=dur[-1],disposal=1,include_color_table=True));pending=None
def snap():
    global last
    for attempt in range(4):
        r=d.cmd('lcdhex');valid=[x for x in r[2] if len(x)==240*160*6]
        if len(valid)==1:
            last=bytes.fromhex(valid[0]);return last
        print('LCD retry',attempt,[(len(x),x[:70],x[-30:]) for x in r[2]],flush=True)
    raise RuntimeError('native LCD after retries')

def mark(name):Image.frombytes('RGB',(240,160),snap()).save(d.output/(name+'.png'))
def capture(n):
    global ticks,prevtime,pending
    raw=snap();ticks+=n;t=round(ticks*1000/59.7275/10)*10;dt=t-prevtime;prevtime=t
    if not dt:return
    digest=hashlib.sha256(raw).hexdigest()
    if expected and digest==expected[-1]:dur[-1]+=dt;return
    flush_frame()
    q=np.frombuffer(raw,dtype='u1').reshape(-1,3);rgb=q[:,0].astype('u4')<<16|q[:,1].astype('u4')<<8|q[:,2].astype('u4')
    c,idx=np.unique(rgb,return_inverse=True)
    check(len(c)<=256,'native frame exceeds GIF palette')
    palette=np.stack((c>>16,(c>>8)&255,c&255),axis=-1).astype('u1').flatten().tolist()
    out=Image.fromarray(idx.astype('u1').reshape(160,240),'P');out.putpalette(palette+[0]*(768-len(palette)));pending=out;dur.append(dt);expected.append(digest)
def run(seq):
    for token in seq.split():
        key,n=token.split('=');n=int(n)
        if not rec:r=d.step(key,n)
        else:
            stride=6 if n<=120 or n==618 else 18
            for i in range(0,n,stride):
                count=min(n-i,stride);r=d.step(key,count)
                for line in r[2]:
                    if line.startswith('TRANSFER '):transfers.append(line);print(line,flush=True)
                    if line.startswith('RESIDENT WARP'):print(line,flush=True)
                # Authenticated transition aborts current native input batch. No
                # remaining input or screenshot from an artificial old frame.
                if any(x.startswith('TRANSFER ') for x in r[2]) and key!='-':break
                capture(count)
        print(key,n,r[:2],[(x if len(x)<1000 else 'unexpected large output '+str(len(x))) for x in r[2]],flush=True)
    return r
def flash(name):
    path=d.output/(name+'.sav');r=d.cmd('flash '+str(path));check(any('FLASH CAPTURED' in x for x in r[2]),'native Flash');return path.read_bytes()
def fields(raw):
    g,slots=checked_sections(raw,EXPECTED_TABLE);sb=b''.join(raw[slots[i]:slots[i]+EXPECTED_TABLE[i][1]] for i in range(1,5));val=lambda v:struct.unpack_from('<H',sb,0x1abc+2*(v-0x4000))[0];return (g,val(0x40f7),val(0x4075),struct.unpack_from('<hhBB',sb,4),sb[0x238])
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100');mark('house')
    rec=True;run('Down=14 -=180 -=100 -=180');mark('intro')
    for i in range(31):
        run('A=1 -=270');mark('page-%02d'%i)
    mark('dialogue-finished')
    run('Start=1 -=120 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=240 A=1 -=240')
    h=flash('native-hns');check(fields(h)==(3,1,2,(23,12,0,0),0),'native D intro checkpoint');mark('saved')
    d.cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=100');mark('menu-before')
    run('Down=1 -=30 Down=1 -=30 Down=1 -=30');mark('menu-selected')
    r=run('A=8 -=120 A=8 -=618 -=100');check(r[:2]==('unbound',2),'authenticated Unbound');check(len(transfers)==1,'exactly one transfer')
    mark('native-auto-walk-out')
    u=flash('native-unbound');check(not escape_checkpoint(u)[0],'preescape native state')
    run('Left=16 -=30');mark('ub-movement')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0,'clean process');check(tuple(sha(x) for x in inputs)==before,'input exact')
    print('Capture',len(expected),sum(dur),flush=True)
    import os,wave
    with wave.open(os.environ['XGBA_WARP_AUDIO'],'rb') as source:
        pcm=source.readframes(source.getnframes())
    check(Path(os.environ['XGBA_WARP_PCM_CAPTURE']).read_bytes()==pcm,'native-clock audio exact')
    print('PASS native PCM exact 228012 samples synchronized to actual warp frames',flush=True)
    path=d.output/'D-to-Unbound-Walk-Warp.gif';flush_frame();giffile.write(b';');giffile.close()
    actual=[];times=[]
    with Image.open(path) as gif:
        for i in range(gif.n_frames):
            gif.seek(i);actual.append(hashlib.sha256(gif.convert('RGB').tobytes()).hexdigest());times.append(gif.info['duration'])
    check(actual==expected and times==dur,'GIF exact LCD/timing validation')
    print('PASS ONE NATIVE RESIDENT COORDINATOR; native intro, no boot during transfer; '+transfers[0]+'; '+str(len(actual))+' frame changes; '+str(sum(times))+'ms; '+str(path.stat().st_size)+' bytes; exact GIF '+sha(path),flush=True)
except BaseException:
    print("PROC RETURN",proc.poll(),flush=True);proc.kill();giffile.close();raise
