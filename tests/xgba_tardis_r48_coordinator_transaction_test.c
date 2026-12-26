/* Exercise the actual coordinator's commit adapter, real filesystem and mock
 * native bus/Flash. No protected ROM or gameplay fixture required. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static uint8_t raw[FLASH],prior[FLASH],next[FLASH],cell;
static char staged[256],ledger[256];
static unsigned restores,writes,mode;
static size_t read_save(struct mCore*c,void**out){(void)c;*out=malloc(FLASH);need(*out!=NULL,"clone allocation");memcpy(*out,raw,FLASH);return FLASH;}
static bool restore_save(struct mCore*c,const void*in,size_t n,bool writeback){(void)c;need(n==FLASH&&writeback,"restore ABI");++restores;memcpy(raw,in,n);if(mode==1&&restores==1){raw[0]^=5;return false;}return true;}
static uint32_t read8(struct mCore*c,uint32_t a){(void)c;need(a==0x02001000,"mock address");return cell;}
static void write8(struct mCore*c,uint32_t a,uint8_t v){(void)c;need(a==0x02001000,"mock address");++writes;cell=v;if(mode==2&&writes==1){/* Candidate swapped after precheck, but before publish. */need(!unlink(staged)&&private_bytes(staged,(const uint8_t*)"changed",7),"swap staged");}}
static bool exact_file(const char*path,const char*want){FILE*f=fopen(path,"rb");if(!f)return false;char b[16]={0};size_t n=fread(b,1,sizeof b,f);bool ok=n==strlen(want)&&!memcmp(b,want,n)&&!ferror(f);return !fclose(f)&&ok;}
static void setup(void){unlink(staged);unlink(ledger);rmdir(ledger);memset(raw,0,sizeof raw);memset(prior,0,sizeof prior);memset(next,0,sizeof next);next[0]=4;cell=1;restores=writes=mode=0;need(private_bytes(staged,(const uint8_t*)"new",3)&&private_bytes(ledger,(const uint8_t*)"old",3),"ledger fixture");}
static uint8_t pair_ram[0x40000];
static uint32_t pair_read8(struct mCore*c,uint32_t a){(void)c;need(a>=0x02000000u&&a<0x02040000u,"pair address");return pair_ram[a-0x02000000u];}
static uint32_t pair_read32(struct mCore*c,uint32_t a){if(a==0x03005008u)return 0x02025000u;if(a==0x0300500cu)return 0x0202a000u;if(a==0x030030f0u)return 0x08056535u;if(a==0x030030f4u)return 0x080565b5u;return pair_read8(c,a)|pair_read8(c,a+1)<<8|pair_read8(c,a+2)<<16|pair_read8(c,a+3)<<24;}
static void pair_write8(struct mCore*c,uint32_t a,uint8_t v){(void)c;need(a>=0x02000000u&&a<0x02040000u,"pair write range");pair_ram[a-0x02000000u]=v;}
static void pair_stage(struct World*w){
 setup();memset(pair_ram,0,sizeof pair_ram);prior[0x34]=2;prior[0xff4]=1;
 prior[0xff8]=0x25;prior[0xff9]=0x20;prior[0xffa]=1;prior[0xffb]=8;prior[0xffc]=3;
 pair_ram[0x25034]=2;prior[0x38]=7;pair_ram[0x25038]=7;pair_ram[0x24284]=7;
 memcpy(next,prior,FLASH);memcpy(raw,prior,FLASH);next[0x38]=8;
 const char*h="26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140";
 for(unsigned i=0;i<32;i++){unsigned x=0;need(sscanf(h+i*2,"%2x",&x)==1,"digest fixture");w->digest[i]=x;}
}
static void pair_test(struct World*w,const char*dir){
 struct mCore*c=w->core;c->busRead8=pair_read8;c->busRead32=pair_read32;c->busWrite8=pair_write8;
 struct LivePlan p={0};
 pair_stage(w);need(pair_party_plan(w,6,prior,next,&p)&&p.n==2,"pair plan both aliases");
 need(r43_native_commit(dir,"candidate.json","state.json",w,prior,next,&p)==R43_COMMITTED&&pair_ram[0x25038]==8&&pair_ram[0x24284]==8&&raw[0x38]==8&&exact_file(ledger,"new"),"pair plan real commit with ledger");
 pair_stage(w);pair_ram[0x24284+500]=9;p.n=0;need(!pair_party_plan(w,6,prior,next,&p)&&p.n==0,"pair stale untouched alias refusal");
 pair_stage(w);next[0x100]=8;need(!pair_party_plan(w,6,prior,next,&p),"pair unrelated Flash refusal");
 pair_stage(w);w->digest[0]^=1;need(!pair_party_plan(w,6,prior,next,&p),"pair exact ROM guard");
 pair_stage(w);need(!pair_party_plan(w,3,prior,next,&p),"pair wrong route guard");
 pair_stage(w);pair_ram[0x25034]=1;need(!pair_party_plan(w,6,prior,next,&p),"pair stale count refusal");
 puts("PASS 6 paired resident adapter cases: common durable commit, unchanged alias, unrelated Flash, ROM, route, count");
}
static void bag_plan_test(struct World*w,const char*dir){
 // Ghost layout section1 only: synthetic party and bag byte geometry,
 // real hash-bound plan parser and native commit; no copyrighted fixture.
 pair_stage(w);
 const char*h=PAIR_GG_ROM;for(unsigned i=0;i<32;i++){unsigned x;need(sscanf(h+i*2,"%2x",&x)==1,"digest");w->digest[i]=x;}
 next[0x430]=4;pair_ram[0x25430]=0;
 uint8_t *snap=pair_native_snapshot(w,prior);need(snap!=NULL,"bag snapshot");
 uint8_t p[128]={0};memcpy(p,"XGBP",4);XgbaProviderSha256(prior,FLASH,p+4);XgbaProviderSha256(next,FLASH,p+36);XgbaProviderSha256(snap,PAIR_SNAPSHOT_SIZE,p+68);put32le(p+100,3);
 put32le(p+104,0x02025038);p[108]=7;p[109]=8;
 put32le(p+112,0x02024284);p[116]=7;p[117]=8;
 put32le(p+120,0x02025430);p[124]=0;p[125]=4;
 char path[256];snprintf(path,sizeof(path),"%s/candidate.plan",dir);need(private_bytes(path,p,sizeof p),"bag plan fixture");
 struct LivePlan plan={0};
 need(paired_bag_plan(w,3,prior,next,snap,path,&plan)&&plan.n==3,"valid combined bag plan");
 pair_ram[0x100]^=1;need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"stale whole snapshot");pair_ram[0x100]^=1;
 next[0x100]^=1;need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"wrong new Flash hash");next[0x100]^=1;
 p[36]^=1;need(!unlink(path)&&private_bytes(path,p,sizeof p),"wrong hash fixture");need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"wrong plan hash");p[36]^=1;
 put32le(p+120,0x02025800);need(!unlink(path)&&private_bytes(path,p,sizeof p),"invalid address fixture");need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"unrelated bag address rejected");
 put32le(p+120,0x02025038);p[124]=7;need(!unlink(path)&&private_bytes(path,p,sizeof p),"duplicate fixture");need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"overlapping party alias rejected");
 put32le(p+120,0x02025430);p[124]=0;next[0x100]^=1;XgbaProviderSha256(next,FLASH,p+36);need(!unlink(path)&&private_bytes(path,p,sizeof p),"scope fixture");need(!paired_bag_plan(w,3,prior,next,snap,path,&plan),"unrelated Flash byte rejected despite correct hash");next[0x100]^=1;XgbaProviderSha256(next,FLASH,p+36);
 need(!unlink(path)&&private_bytes(path,p,sizeof p),"restore plan");need(paired_bag_plan(w,3,prior,next,snap,path,&plan),"restored plan");
 need(r43_native_commit(dir,"candidate.json","state.json",w,prior,next,&plan)==R43_COMMITTED&&pair_ram[0x25430]==4&&raw[0x430]==4&&exact_file(ledger,"new"),"common combined commit");
 free(snap);unlink(path);puts("PASS 8 paired bag host cases: exact plan, stale full snapshot, wrong hash, no unrelated/overlapping native writes, Flash scope and common commit");
}
/* Two independent mock native cores exercise the actual common joint
 * production transaction and complete snapshot readback. No shared RAM alias. */
static struct mCore jc[2];static struct GBA jgba[2];static struct World jw[2];
static uint8_t jflash[2][FLASH],jold[2][FLASH],jnext[2][FLASH],jram[2][PAIR_SNAPSHOT_RAM];
static unsigned jfail,jwrites[2],jrestores[2];
static unsigned ji(struct mCore*c){need(c==jc||c==jc+1,"joint mock core");return c==jc+1;}
static size_t jclone(struct mCore*c,void**o){*o=malloc(FLASH);need(*o!=NULL,"joint clone");memcpy(*o,jflash[ji(c)],FLASH);return FLASH;}
static bool jrestore(struct mCore*c,const void*in,size_t n,bool writeback){unsigned i=ji(c);need(n==FLASH&&writeback,"joint restore ABI");jrestores[i]++;memcpy(jflash[i],in,n);if(jfail==1&&i==1&&jrestores[i]==1){jflash[i][0]^=1;return false;}return true;}
static uint32_t jread8(struct mCore*c,uint32_t a){need(a>=0x02000000u&&a<0x02040000u,"joint mock address");return jram[ji(c)][a-0x02000000u];}
static uint32_t jread32(struct mCore*c,uint32_t a){if(a==0x03005008u)return 0x02025000u;if(a==0x0300500cu)return 0x0202a000u;if(a==0x03005010u)return 0x02010000u;if(a==0x030030f0u)return 0x08056535u;if(a==0x030030f4u)return 0x080565b5u;return jread8(c,a)|jread8(c,a+1)<<8|jread8(c,a+2)<<16|jread8(c,a+3)<<24;}
static void jwrite8(struct mCore*c,uint32_t a,uint8_t v){unsigned i=ji(c);jwrites[i]++;jram[i][a-0x02000000u]=v;if(jfail==2&&i==1&&jwrites[i]==1)jram[i][a-0x02000000u]^=1;if(jfail==3&&i==1&&jwrites[i]==1){need(!unlink(staged)&&private_bytes(staged,(const uint8_t*)"bad",3),"joint candidate substitution");}}
static void jsetup(struct JointTransaction*x){
 memset(x,0,sizeof *x);setup();memset(jflash,0,sizeof jflash);memset(jold,0,sizeof jold);memset(jnext,0,sizeof jnext);memset(jram,0,sizeof jram);memset(jwrites,0,sizeof jwrites);memset(jrestores,0,sizeof jrestores);jfail=0;
 for(unsigned i=0;i<2;i++){
  jc[i]=(struct mCore){0};jgba[i]=(struct GBA){0};jc[i].board=jgba+i;jc[i].savedataClone=jclone;jc[i].savedataRestore=jrestore;jc[i].busRead8=jread8;jc[i].busRead32=jread32;jc[i].busWrite8=jwrite8;
  jw[i]=(struct World){.core=jc+i};jnext[i][0]=4+i;jram[i][0x10004]=1+i;
  struct JointPeer*p=x->peer+i;p->w=jw+i;p->old=jold[i];p->next=jnext[i];p->pc=0x02010000u;p->rtc_len=0;p->expect=pair_native_snapshot(jw+i,jold[i]);p->after=malloc(PAIR_SNAPSHOT_SIZE);need(p->expect&&p->after,"joint test snapshots");
  memcpy(p->after,p->expect,PAIR_SNAPSHOT_SIZE);XgbaProviderSha256(jnext[i],FLASH,p->after+36);p->after[PAIR_SNAPSHOT_HEAD+0x10004]=9+i;
  p->plan=(struct LivePlan){.bytes={{0x02010004u,1+i,9+i}},.n=1};
 }
}
static void jfree(struct JointTransaction*x){for(unsigned i=0;i<2;i++){free((void*)x->peer[i].expect);free(x->peer[i].after);}}
static void joint_tests(const char*dir){
 struct JointTransaction x;
 jsetup(&x);need(joint_native_commit(dir,&x)==R43_COMMITTED&&joint_verify(&x,true)&&exact_file(ledger,"new"),"joint two-peer durable commit");jfree(&x);
 jsetup(&x);jram[1][0x123]^=1;need(joint_native_commit(dir,&x)==R43_PRECHECK_FAILED&&!jrestores[0]&&!jwrites[0]&&exact_file(ledger,"old"),"joint untouched target stale byte");jfree(&x);
 jsetup(&x);jfail=1;need(joint_native_commit(dir,&x)==R43_RESTORED&&joint_verify(&x,false)&&exact_file(ledger,"old"),"joint target partial Flash rollback");jfree(&x);
 jsetup(&x);jfail=2;need(joint_native_commit(dir,&x)==R43_RESTORED&&joint_verify(&x,false)&&exact_file(ledger,"old"),"joint target partial RAM rollback");jfree(&x);
 jsetup(&x);jfail=3;need(joint_native_commit(dir,&x)==R43_RESTORED&&joint_verify(&x,false)&&exact_file(ledger,"old")&&exact_file(staged,"bad"),"joint candidate substitution rollback");jfree(&x);
 jsetup(&x);need(!unlink(ledger)&&!mkdir(ledger,0700),"joint rename failure");need(joint_native_commit(dir,&x)==R43_RESTORED&&joint_verify(&x,false)&&exact_file(staged,"new"),"joint publication failure rollback");jfree(&x);
 need(!rmdir(ledger),"joint failed destination clean");
 need(joint_address(3,0x02010004,0x02025000,0x02010000,true)&&!joint_address(3,0x02025038,0x02025000,0x02010000,true)&&!joint_address(6,0x02010004+58*30,0x02025000,0x02010000,true)&&joint_address(6,0x0203c354,0x02025000,0x02010000,false),"joint directional reviewed address scope");
 puts("PASS 7 common joint host cases: dual commit, stale untouched alias, target partial Flash/RAM rollback, candidate swap, rename failure, directional address scope");
}
int main(void){
 char dir[]="/tmp/xgba-r48-production-XXXXXX";need(mkdtemp(dir)!=NULL,"temp dir");
 snprintf(staged,sizeof staged,"%s/candidate.json",dir);snprintf(ledger,sizeof ledger,"%s/state.json",dir);
 struct GBA gba={0};struct mCore c={0};c.board=&gba;c.savedataClone=read_save;c.savedataRestore=restore_save;c.busRead8=read8;c.busWrite8=write8;struct World w={.core=&c};
 struct LivePlan p={.bytes={{0x02001000,1,2}},.n=1},empty={0};
 #define COMMIT(a,b,q) r43_native_commit(dir,"candidate.json","state.json",&w,a,b,q)
 setup();need(COMMIT(prior,next,&p)==R43_COMMITTED&&raw[0]==4&&cell==2&&restores==1&&writes==1&&exact_file(ledger,"new")&&access(staged,F_OK),"changed native commit");
 setup();need(COMMIT(prior,prior,&empty)==R43_COMMITTED&&!restores&&!writes&&raw[0]==0&&exact_file(ledger,"new"),"no-delta commit must publish without touching Flash");
 setup();cell=3;need(COMMIT(prior,next,&p)==R43_PRECHECK_FAILED&&!restores&&!writes&&exact_file(ledger,"old"),"stale RAM should refuse without mutation");
 setup();raw[0]=9;need(COMMIT(prior,next,&p)==R43_PRECHECK_FAILED&&!restores&&!writes&&exact_file(ledger,"old"),"stale Flash should refuse without mutation");
 setup();need(!unlink(staged)&&!symlink(ledger,staged),"symlink fixture");need(COMMIT(prior,next,&p)==R43_PRECHECK_FAILED&&!restores&&!writes&&exact_file(ledger,"old"),"candidate symlink refusal");
 setup();need(!unlink(staged)&&!mkfifo(staged,0600),"fifo fixture");need(COMMIT(prior,next,&p)==R43_PRECHECK_FAILED&&!restores&&!writes&&exact_file(ledger,"old"),"candidate FIFO refusal");
 setup();mode=1;need(COMMIT(prior,next,&p)==R43_RESTORED&&raw[0]==0&&cell==1&&restores==2&&exact_file(ledger,"old"),"partial Flash failure rollback");
 setup();mode=2;need(COMMIT(prior,next,&p)==R43_RESTORED&&raw[0]==0&&cell==1&&restores==2&&writes==2&&exact_file(ledger,"old")&&exact_file(staged,"changed"),"candidate substitution rollback");
 setup();need(!unlink(ledger)&&!mkdir(ledger,0700),"rename failure fixture");need(COMMIT(prior,next,&p)==R43_RESTORED&&raw[0]==0&&cell==1&&restores==2&&writes==2&&exact_file(staged,"new"),"publish failure rollback");
 setup();uint8_t saved[FLASH+16]={0};for(unsigned i=0;i<16;i++)saved[FLASH+i]=(uint8_t)(i+23);gba.memory.savedata.vf=VFileMemChunk(saved,sizeof saved);need(gba.memory.savedata.vf!=NULL,"RTC VFile");
 uint8_t rtc[16];need(COMMIT(prior,next,&p)==R43_COMMITTED&&rtc_snapshot(&w,rtc)==16&&!memcmp(rtc,saved+FLASH,16),"native trailer retained");gba.memory.savedata.vf->close(gba.memory.savedata.vf);gba.memory.savedata.vf=NULL;
 pair_test(&w,dir);bag_plan_test(&w,dir);joint_tests(dir);
 unlink(staged);unlink(ledger);need(!rmdir(dir),"clean fixture");puts("PASS 10 production coordinator transaction cases with real ledger files: changed and exact commit, stale RAM/Flash, symlink/FIFO rejection, partial write, candidate substitution, rename failure, RTC");return 0;
}
