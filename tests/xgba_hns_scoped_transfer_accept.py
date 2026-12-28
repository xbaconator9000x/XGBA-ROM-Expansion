from pathlib import Path
import os,subprocess,time,shutil,json
from test_xgba_three_resident_prepared import PreparedThree
from xgba_hns_first_visit_rr import *
from xgba_three_resident_prepared import flash
from xgba_paged_pc import DurabilityUncertain
base=Path(os.environ['XGBA_R130_ROOT']);priv=base/'r131-private';out=Path(os.environ.get('XGBA_R131_OUT',str(base/'r131-live')));out.mkdir(mode=0o700,exist_ok=False)
f=PreparedThree();f.setUp()
try:
 old=f.owner;old.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
 seeded,provenance=provision(old,f.extended)
 trainer=capture(RR,old.carts[RR].original,old.recover_joint()[1][RR]).player
 # same-file migration in a separately retained private copy
 path=out/'owner.json';shutil.copyfile(old.path,path);path.chmod(0o600)
 legacy=PreparedDormantOwner(path,old.bindings,tuple(old.carts.values()))
 owner=ScopedOwner(path,f.extended,tuple(old.carts.values()),trainer)
 old_sha=owner.register(legacy,seeded);print('scoped seed receipt',old_sha,flush=True)
 shutil.copyfile(path,out/'before-owner.private.json');(out/'before-owner.private.json').chmod(0o600)
 p=subprocess.Popen([str(priv/'scoped-probe'),str(base/'pair2/rr-selector.gba'),str(base/'pair2/gg-selector.gba'),str(base/'r130-hns-save/radical-red.sav'),str(base/'r130-hns-save/ghost-grey.sav'),str(base/'r129-prepared-portal.private.gba'),str(priv/'hns-first-visit.private.sav')],cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 log=(out/'native.log').open('w');controls=(out/'controls.txt').open('w')
 def send(cmd):controls.write(cmd);controls.flush();p.stdin.write(cmd);p.stdin.flush()
 def until(want):
  while True:
   line=p.stdout.readline()
   if not line:raise RuntimeError('native process ended before '+want)
   log.write(line);log.flush();print(line,end='',flush=True)
   if want in line:return
 try:
  until('THREE CORES')
  send('step Up 8\nstep - 30\nstep A 8\nstep - 120\nstep A 8\nstep - 80\nstep A 8\nstep - 80\ntap Down 5\nstep - 30\nstep A 8\nstep - 80\nstep A 8\nstep - 120\nrequest\n')
  until('awaiting private owner plan')
  raw={k:(out/(k+'.bin')).read_bytes() for k in ('rr-request','gg-before','gg-frozen','hns-boarded','hns-frozen')}
  oam={k:tuple((out/(k+'.'+ext)).read_bytes() for ext in ('oam','vram')) for k in ('hns-cold','hns-boarded')}
  sha,s,fl,bag,candidate=owner.prepare(raw,oam);print('candidate',digest(candidate),digest(fl[HNS]),flush=True)
  (out/'candidate.bin').write_bytes(candidate);send('stage candidate.bin\n');until('awaiting durable owner publication')
  assert owner.recover_joint()[2]==sha
  try:receipt=owner.publish(raw,oam,(out/'hns-staged.bin').read_bytes())
  except DurabilityUncertain:raise # stop and recover owner, never rollback uncertain publication
  except Exception:send('abort\n');until('ROLLBACK');raise
  print('durable active arrival owner',receipt,flush=True);shutil.copyfile(path,out/'arrival-owner.private.json');(out/'arrival-owner.private.json').chmod(0o600)
  send('commit owner.json '+receipt+'\n');until('scoped owner active')
  # Native H&S Start menu may omit party due local pre-starter flags. Do not alter.
  send('snap arrival-field.bin\nstep Start 8\nstep - 70\nshot\n')
  time.sleep(1)
  print('inspect menu before native Save',flush=True)
  # Pre-starter menu was Bag / Pokegear / player / Save / Options / Exit.
  send('tap Down 3\nstep - 30\nstep A 8\nstep - 100\nstep A 8\nstep - 1200\nstep A 8\nstep - 120\nsnap saved.bin\nstep - 240\nsnap stable.bin\nquit\n')
  p.stdin.close()
  for line in p.stdout:log.write(line);log.flush();print(line,end='',flush=True)
  if p.wait()!=0:raise RuntimeError('native scoped probe failed')
  saved=(out/'saved.bin').read_bytes();stable=(out/'stable.bin').read_bytes()
  receipt=owner.ordinary_save(saved,stable);print('durable ordinary Save owner',receipt,flush=True)
  (out/'saved.private.sav').write_bytes(flash(saved))
  shutil.copyfile(path,out/'final-owner.private.json');(out/'final-owner.private.json').chmod(0o600)
  print(json.dumps({'provenance':provenance,'final':receipt,'save_sha':digest(flash(saved))}),flush=True)
 finally:
  if p.poll() is None:p.terminate();p.wait()
  log.close();controls.close()
finally:f.doCleanups()
