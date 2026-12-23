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
int main(int argc,char **argv){
 require(argc==6,"HNS.gba copied-HNS.sav RR-return.gba copied-RR.sav output-dir");
 const char *hs="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c";
 const char *rs="af935e26ebd1d3639882d48aea6892c6a1d4c01ca68f58d13b9b4fd4660e3738";
 const char *hfs="729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424";
 const char *rfs="f88a6a851b4ef9cc042c24db81d081fdfb7273e2b3d48d2a1d5f8ad31f6cd62c";
 uint8_t *h=checked(argv[1],32u<<20,hs),hd[32];uint8_t *hf=checked(argv[2],131072,hfs);XgbaProviderSha256(h,32u<<20,hd);
 mColor *hl=calloc(240*160,sizeof(mColor));require(hl!=NULL,"source LCD");
 mLogSetDefaultLogger(&trip_logger);struct mCore *source=mount(h,32u<<20,argv[2],hl);
 source->rtc.override=RTC_FIXED;source->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,source,"hns-radical-red",hd,1u<<6,1);
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);
 for(int i=0;i<4;i++)tap(source,1,180);
 for(int i=0;i<5;i++)tap(source,128,20);
 capture(argv[5],"hns-kanto-selected",hl);
 tap(source,1,120);tap(source,1,120);
 take(&a,source,hd,6,1);
 capture(argv[5],"hns-suspended",hl);
 size_t sz=source->stateSize(source);uint8_t *p=malloc(sz),*q=malloc(sz);require(p&&q&&source->saveState(source,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd);
 uint8_t *r=checked(argv[3],32u<<20,rs),rd[32];uint8_t *rf=checked(argv[4],131072,rfs);XgbaProviderSha256(r,32u<<20,rd);
 mColor *rl=calloc(240*160,sizeof(mColor));require(rl!=NULL,"destination LCD");
 struct mCore *dest=mount(r,32u<<20,argv[4],rl);dest->rtc.override=RTC_FIXED;dest->rtc.value=1797991200000LL;
 struct XgbaGbaDevice d;arm(&d,dest,"radical-red-hns",rd,1u<<7,2);
 run(dest,0,1000);run(dest,8,8);run(dest,0,90);run(dest,1,8);run(dest,0,180);
 run(dest,1,8);run(dest,0,120);run(dest,1,8);run(dest,0,160);run(dest,1,8);run(dest,0,210);
 capture(argv[5],"rr-native-arrival",rl);
 unsigned header=dest->busRead32(dest,0x02036dfc);
 fprintf(stderr,"RR active map layout=%08x, saveblock=%08x\n",header,xy(dest,20,14));
 require(header==0x082dd4c0&&xy(dest,20,14),"RR Pallet verified native arrival at 20,14");
 run(dest,16,16);run(dest,0,60);capture(argv[5],"rr-native-step",rl);
 require(xy(dest,21,14),"native right step");
 run(dest,32,16);run(dest,0,50);
 require(xy(dest,20,14),"native left step");
 run(dest,64,8);run(dest,0,40);
 require(xy(dest,20,14),"box blocks walk north");
 run(dest,1,8);run(dest,0,120);
 capture(argv[5],"rr-return-dialogue",rl);
 run(dest,1,8);run(dest,0,160);
 take(&d,dest,rd,7,2);
 capture(argv[5],"rr-return-accepted",rl);
 require(source->saveState(source,q)&&!memcmp(p,q,sz),"suspended source CPU/PPU unchanged");
 XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended source LCD unchanged");
 void *x=NULL;size_t n=dest->savedataClone(dest,&x);require(n==131072&&x&&!memcmp(x,rf,n),"RR Flash untouched");free(x);
 x=NULL;n=source->savedataClone(source,&x);require(n==131072&&x&&!memcmp(x,hf,n),"HNS Flash untouched");free(x);
 dest->deinit(dest);
 tap(source,1,120);capture(argv[5],"hns-resumed",hl);
 tap(source,16,40);capture(argv[5],"hns-control-after-return",hl);
 XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd2);require(memcmp(lcd,lcd2,32)!=0,"source accepted native control");
 source->deinit(source);free(r);free(h);free(rl);free(hl);free(p);free(q);free(hf);free(rf);
 puts("PASS_NATIVE_RR_ROUNDTRIP outbound=6 return=7 rr_pallet=3,0 rr_approach=20,14 shared_writes=0 source_suspended_exact=1");return 0;
}
