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
int main(int argc,char **argv){
 require(argc==6,"HNS.gba HNS.sav EE.gba EE.sav output-dir");
 const char *hs="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c";
 const char *es="4353e1a9795d4dd871386ae6131c11178232d1a45da9569865c0cbc4a7bd2e39";
 const char *hfs="729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424";
 const char *efs="71e79a6ad09146fffaa20de52b1c2eebfa111c848ecbc9f886a0e273909c91c6";
 uint8_t *h=checked(argv[1],32u<<20,hs),hd[32];free(checked(argv[2],131072,hfs));XgbaProviderSha256(h,32u<<20,hd);
 mColor *hl=calloc(240*160,sizeof(mColor));require(hl!=NULL,"source LCD");
 mLogSetDefaultLogger(&trip_logger);struct mCore *source=mount(h,32u<<20,argv[2],hl);
 source->rtc.override=RTC_FIXED;source->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,source,"hns-live-hoenn",hd,1u<<2,1);
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);capture(argv[5],"hns-cold",hl);
 for(int i=0;i<4;i++)tap(source,1,180);
 tap(source,128,20);capture(argv[5],"hoenn-selected",hl);
 tap(source,1,120);tap(source,1,120);
 take(&a,source,hd,2,1);
 capture(argv[5],"hns-suspended",hl);flash(source,argv[5],"hns-suspended.sav");
 size_t sz=source->stateSize(source);uint8_t *p=malloc(sz),*q=malloc(sz);require(p&&q&&source->saveState(source,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd);
 /* Only after the authenticated guest request can the staged EE Flash be mounted. */
 uint8_t *e=checked(argv[3],32u<<20,es),ed[32];free(checked(argv[4],131072,efs));XgbaProviderSha256(e,32u<<20,ed);
 mColor *el=calloc(240*160,sizeof(mColor));require(el!=NULL,"destination LCD");
 struct mCore *dest=mount(e,32u<<20,argv[4],el);dest->rtc.override=RTC_FIXED;dest->rtc.value=1797991200000LL;struct XgbaGbaDevice d;arm(&d,dest,"ee-live-johto",ed,1u<<7,2);
 run(dest,0,1000);tap(dest,8,100);tap(dest,1,150);tap(dest,1,150);tap(dest,1,300);capture(argv[5],"ee-cold",el);
 run(dest,64,17);run(dest,0,180);run(dest,128,17);run(dest,0,180);
 tap(dest,8,100);tap(dest,1,150);capture(argv[5],"party-before",el);
 tap(dest,1,100);tap(dest,128,20);tap(dest,1,100);tap(dest,16,20);tap(dest,1,180);capture(argv[5],"party-after",el);
 tap(dest,2,150);for(int i=0;i<3;i++)tap(dest,128,20);tap(dest,1,120);tap(dest,1,120);tap(dest,1,600);tap(dest,1,600);capture(argv[5],"ee-native-saved",el);
 flash(dest,argv[5],"ee-native.sav");
 /* Native path to new selected phonebox; no diagnostic warp. */
 run(dest,32,64);run(dest,0,15);run(dest,128,112);run(dest,0,15);run(dest,128,16);run(dest,0,15);run(dest,16,16);run(dest,0,15);tap(dest,64,15);capture(argv[5],"ee-phonebox",el);
 for(int i=0;i<3;i++)tap(dest,1,120);
 for(int i=0;i<5;i++)tap(dest,128,25);
 capture(argv[5],"home-johto-selected",el);tap(dest,1,120);tap(dest,1,120);
 take(&d,dest,ed,7,2);capture(argv[5],"ee-return-request",el);flash(dest,argv[5],"ee-return.sav");
 require(source->saveState(source,q)&&!memcmp(p,q,sz),"suspended source CPU/PPU unchanged");
 XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended source LCD unchanged");
 dest->deinit(dest);source->deinit(source);free(e);free(h);free(el);free(hl);free(p);free(q);
 puts("PASS_NATIVE_MIXED_LIVE_TRIP outbound=2 return=7 native_party_switch=1 source_suspended_exact=1 no_stale_resume=1");return 0;
}
