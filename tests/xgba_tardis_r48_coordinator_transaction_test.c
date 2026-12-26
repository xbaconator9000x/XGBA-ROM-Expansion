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
static uint32_t pair_read32(struct mCore*c,uint32_t a){if(a==0x03005008u)return 0x02025000u;return pair_read8(c,a)|pair_read8(c,a+1)<<8|pair_read8(c,a+2)<<16|pair_read8(c,a+3)<<24;}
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
 pair_test(&w,dir);
 unlink(staged);unlink(ledger);need(!rmdir(dir),"clean fixture");puts("PASS 10 production coordinator transaction cases with real ledger files: changed and exact commit, stale RAM/Flash, symlink/FIFO rejection, partial write, candidate substitution, rename failure, RTC");return 0;
}
