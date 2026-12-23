/* Same-process authenticated H&S/EE native roster edit with no stale source resume. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
static void capture(const char *dir,const char *name,const mColor *lcd){
 char p[4096];require(snprintf(p,sizeof(p),"%s/%s.ppm",dir,name)<(int)sizeof(p),"capture path");ppm(p,lcd);
}
static void arm(struct XgbaGbaDevice *d,struct mCore *c,const char *id,const uint8_t sha[32],uint32_t mask,uint64_t gen){
 struct XgbaMgbaProviderV1 h={.abi_version=1,.struct_size=sizeof(h),.lookup=deny_lookup,.read=deny_read};require(strlen(id)<sizeof(h.source_id),"identity size");strcpy(h.source_id,id);memcpy(h.source_sha256,sha,32);
 require(!XgbaDeviceInit(d,&h,1,h.source_id,sha),"provider init");((struct GBA*)c->board)->xgbaDevice=d;require(XgbaTardisArm(d,sha,mask,gen),"arm route");
}
static void tap(struct mCore *c,unsigned key,unsigned idle){run(c,key,1);run(c,0,idle);}
static void take(struct XgbaGbaDevice *d,struct mCore *c,const uint8_t sha[32],unsigned target,unsigned generation){
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(d,&q)&&q.target==target&&q.generation==generation&&!memcmp(q.source_sha256,sha,32),"authenticated guest transfer");
 require(!XgbaTardisTake(d,&q),"request consumed exactly once");XgbaTardisDisarm(d);((struct GBA*)c->board)->xgbaDevice=NULL;
}
static void flash(struct mCore *c,const char *dir,const char *name){
 void *raw=NULL;size_t n=c->savedataClone(c,&raw);require(n==131072&&raw,"exact native Flash clone");
 char p[4096];require(snprintf(p,sizeof(p),"%s/%s",dir,name)<(int)sizeof(p),"Flash path");
 FILE *f=fopen(p,"wbx");require(f&&fwrite(raw,1,n,f)==n,"write private clone");require(!fclose(f),"close clone");free(raw);
}
static unsigned xy(struct mCore *c,unsigned x,unsigned y){
 for(unsigned off=0x03005000;off<=0x03005020;off+=4){
  unsigned p=c->busRead32(c,off);if(p<0x02000000||p>0x0203fff8||(p&3u))continue;
  if(c->busRead16(c,p)==x && c->busRead16(c,p+2)==y && c->busRead16(c,p+4)==3)return p;
 }
 return 0;
}
static void cold_fr(struct mCore *c){
 run(c,0,1000);run(c,8,8);run(c,0,90);run(c,1,8);run(c,0,180);
 run(c,1,8);run(c,0,120);run(c,1,8);run(c,0,160);run(c,1,8);run(c,0,210);
}
static void open_directions(struct mCore *c,int advances){
 run(c,64,8);run(c,0,40);run(c,1,8);run(c,0,120);
 for(int i=0;i<advances;i++)tap(c,1,24);
}
static void selected(struct mCore *c,int row){
 for(int i=0;i<row;i++)tap(c,128,24);
}
static void submit(struct mCore *c){
 run(c,1,8);run(c,0,120);run(c,1,8);run(c,0,160);
}
static void same_flash(struct mCore *c,const uint8_t *old){
 void *b=NULL;size_t n=c->savedataClone(c,&b);
 require(n==131072&&b&&!memcmp(b,old,n),"exact native Flash remained unchanged");free(b);
}
int main(int argc,char **argv){
 require(argc==6,"GG-direct.gba copied-GG.sav RR-direct.gba copied-RR.sav output-dir");
 const char *gs="c710a0880e0a541eb664f9e098ac8698743b96f76db0875490c4415664857c19";
 const char *rs="4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb";
 const char *gfs="5bd689971776149c47425ade32417877b871df6d77cda60f71a4324c9bdc2e3b";
 const char *rfs="f88a6a851b4ef9cc042c24db81d081fdfb7273e2b3d48d2a1d5f8ad31f6cd62c";
 uint8_t *g=checked(argv[1],32u<<20,gs),gd[32];uint8_t *gf=checked(argv[2],131072,gfs);XgbaProviderSha256(g,32u<<20,gd);
 mColor *gl=calloc(240*160,sizeof(mColor));require(gl!=NULL,"Ghost Grey LCD");
 mLogSetDefaultLogger(&trip_logger);struct mCore *ghost=mount(g,32u<<20,argv[2],gl);
 ghost->rtc.override=RTC_FIXED;ghost->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,ghost,"ghost-grey-to-radical-red",gd,1u<<6,10);
 cold_fr(ghost);require(ghost->busRead32(ghost,0x02036dfc)==0x082dd4c0&&xy(ghost,25,14),"native Ghost Pallet staging position");
 capture(argv[5],"gg-native-origin",gl);
 open_directions(ghost,3);selected(ghost,1);submit(ghost);
 capture(argv[5],"gg-hoenn-unarmed-refusal",gl);
 struct XgbaTardisRequest refused={0};require(!XgbaTardisTake(&a,&refused),"unsupported Hoenn request refused");
 for(int i=0;i<2;i++)tap(ghost,2,100);
 open_directions(ghost,3);selected(ghost,4);
 capture(argv[5],"gg-radical-red-selected",gl);submit(ghost);
 take(&a,ghost,gd,6,10);
 capture(argv[5],"gg-suspended",gl);
 size_t sz=ghost->stateSize(ghost);uint8_t *p=malloc(sz),*q=malloc(sz);require(p&&q&&ghost->saveState(ghost,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)gl,240*160*sizeof(mColor),lcd);
 uint8_t *r=checked(argv[3],32u<<20,rs),rd[32];uint8_t *rf=checked(argv[4],131072,rfs);XgbaProviderSha256(r,32u<<20,rd);
 mColor *rl=calloc(240*160,sizeof(mColor));require(rl!=NULL,"Radical Red LCD");
 struct mCore *rad=mount(r,32u<<20,argv[4],rl);rad->rtc.override=RTC_FIXED;rad->rtc.value=1797991200000LL;
 struct XgbaGbaDevice d;arm(&d,rad,"radical-red-to-ghost-grey",rd,1u<<3,11);
 cold_fr(rad);
 require(rad->busRead32(rad,0x02036dfc)==0x082dd4c0&&xy(rad,20,14),"native Radical Red Pallet arrival");
 capture(argv[5],"rr-native-arrival",rl);
 run(rad,16,16);run(rad,0,60);require(xy(rad,21,14),"native Radical Red right step");
 capture(argv[5],"rr-native-movement",rl);
 run(rad,32,16);run(rad,0,50);require(xy(rad,20,14),"native Radical Red left step");
 open_directions(rad,2);selected(rad,2);
 capture(argv[5],"rr-ghost-grey-selected",rl);submit(rad);
 take(&d,rad,rd,3,11);
 capture(argv[5],"rr-ghost-grey-request",rl);
 require(ghost->saveState(ghost,q)&&!memcmp(p,q,sz),"suspended Ghost Grey CPU/PPU unchanged");
 XgbaProviderSha256((const uint8_t*)gl,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended Ghost Grey LCD unchanged");
 same_flash(rad,rf);same_flash(ghost,gf);rad->deinit(rad);
 tap(ghost,1,120);require(xy(ghost,25,14),"Ghost Grey resumed at same position");
 run(ghost,16,16);run(ghost,0,60);require(xy(ghost,26,14),"native Ghost Grey movement after return");
 capture(argv[5],"gg-resumed",gl);same_flash(ghost,gf);
 ghost->deinit(ghost);free(r);free(g);free(rl);free(gl);free(p);free(q);free(gf);free(rf);
 puts("PASS_NATIVE_GHOST_RADICAL_DIRECT outbound=6 return=3 home_mounted=0 unsupported_refused=1 shared_writes=0 both_flash_exact=1 source_suspended_exact=1");return 0;
}
