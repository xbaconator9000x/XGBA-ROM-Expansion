/* Same-process direct native round trip: Unbound and Radical Red only. */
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
static unsigned xy(struct mCore *c,unsigned x,unsigned y,unsigned map){
 for(unsigned off=0x03005000;off<=0x03005020;off+=4){
  unsigned p=c->busRead32(c,off);if(p<0x02000000||p>0x0203fff8||(p&3u))continue;
  if(c->busRead16(c,p)==x && c->busRead16(c,p+2)==y && c->busRead16(c,p+4)==map)return p;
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
 require(argc==6||argc==7,"Unbound-direct.gba copied-Unbound.sav RR-direct.gba copied-RR.sav output-dir [--diagnostic-frozen]");
 const int frozen=argc==7;
 require(!frozen||!strcmp(argv[6],"--diagnostic-frozen"),"Unknown option");
 const char *us="b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa";
 const char *rs="4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb";
 const char *ufs=frozen?"c45942d60ff62077894af3114351fe9e1c46f1d8178f3d0133c03e447bf9ab4f":"45adf5519135e889d9f5ca2b384714afbd6127a9ded033e23cb8cb2f1a244b01";
 const char *rfs="f88a6a851b4ef9cc042c24db81d081fdfb7273e2b3d48d2a1d5f8ad31f6cd62c";
 uint8_t *u=checked(argv[1],32u<<20,us),ud[32];
 uint8_t *uf=checked(argv[2],131072,ufs);XgbaProviderSha256(u,32u<<20,ud);
 mColor *ul=calloc(240*160,sizeof(mColor));require(ul!=NULL,"Unbound LCD");
 mLogSetDefaultLogger(&trip_logger);struct mCore *unbound=mount(u,32u<<20,argv[2],ul);
 unbound->rtc.override=RTC_FIXED;unbound->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,unbound,"unbound-to-radical-red",ud,1u<<6,20);
 run(unbound,0,1000);tap(unbound,8,90);tap(unbound,1,180);tap(unbound,1,180);run(unbound,0,180);
 if(frozen){run(unbound,16,16);run(unbound,0,20);}
 unsigned ux=frozen?25:3,uy=frozen?12:4,map=frozen?0x4203:0x0a04;
 require(xy(unbound,ux,uy,map),"native Unbound staging position");
 capture(argv[5],"ub-native-origin",ul);
 open_directions(unbound,3);selected(unbound,1);submit(unbound);
 capture(argv[5],"ub-hoenn-unarmed-refusal",ul);
 struct XgbaTardisRequest refused={0};require(!XgbaTardisTake(&a,&refused),"unsupported Hoenn request refused");
 for(int i=0;i<2;i++)tap(unbound,2,100);
 open_directions(unbound,3);selected(unbound,4);
 capture(argv[5],"ub-radical-red-selected",ul);submit(unbound);
 take(&a,unbound,ud,6,20);capture(argv[5],"ub-suspended",ul);
 size_t sz=unbound->stateSize(unbound);uint8_t *p=malloc(sz),*q=malloc(sz);
 require(p&&q&&unbound->saveState(unbound,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)ul,240*160*sizeof(mColor),lcd);
 uint8_t *r=checked(argv[3],32u<<20,rs),rd[32];uint8_t *rf=checked(argv[4],131072,rfs);XgbaProviderSha256(r,32u<<20,rd);
 mColor *rl=calloc(240*160,sizeof(mColor));require(rl!=NULL,"Radical Red LCD");
 struct mCore *rad=mount(r,32u<<20,argv[4],rl);rad->rtc.override=RTC_FIXED;rad->rtc.value=1797991200000LL;
 struct XgbaGbaDevice d;arm(&d,rad,"radical-red-to-unbound",rd,1u<<4,21);
 cold_fr(rad);
 require(rad->busRead32(rad,0x02036dfc)==0x082dd4c0&&xy(rad,20,14,3),"native Radical Red Pallet arrival");
 capture(argv[5],"rr-native-arrival",rl);
 run(rad,16,16);run(rad,0,60);require(xy(rad,21,14,3),"native Radical Red right step");
 run(rad,32,16);run(rad,0,50);require(xy(rad,20,14,3),"native Radical Red left step");
 open_directions(rad,2);selected(rad,3);
 capture(argv[5],"rr-unbound-selected",rl);submit(rad);
 take(&d,rad,rd,4,21);capture(argv[5],"rr-unbound-request",rl);
 require(unbound->saveState(unbound,q)&&!memcmp(p,q,sz),"suspended Unbound CPU/PPU unchanged");
 XgbaProviderSha256((const uint8_t*)ul,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended Unbound LCD unchanged");
 same_flash(rad,rf);same_flash(unbound,uf);rad->deinit(rad);
 tap(unbound,1,120);require(xy(unbound,ux,uy,map),"Unbound resumed at same position");
 run(unbound,frozen?32:128,16);run(unbound,0,60);
 require(xy(unbound,frozen?24:3,frozen?uy:uy+1,map),"native Unbound movement after return");
 capture(argv[5],"ub-resumed",ul);same_flash(unbound,uf);
 unbound->deinit(unbound);free(r);free(u);free(rl);free(ul);free(p);free(q);free(uf);free(rf);
 printf("PASS_NATIVE_UNBOUND_RADICAL_DIRECT outbound=6 return=4 home_mounted=0 unsupported_refused=1 shared_writes=0 both_flash_exact=1 source_suspended_exact=1 diagnostic_frozen=%d\n",frozen);return 0;
}
