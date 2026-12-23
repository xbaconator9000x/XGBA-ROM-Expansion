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
static void tap(struct mCore *c,unsigned k,unsigned n){run(c,k,1);run(c,0,n);}
static void take(struct XgbaGbaDevice *d,struct mCore *c,const uint8_t sha[32],unsigned target,unsigned generation){
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(d,&q)&&q.target==target&&q.generation==generation&&!memcmp(q.source_sha256,sha,32),"authenticated guest transfer");
 require(!XgbaTardisTake(d,&q),"request consumed exactly once");XgbaTardisDisarm(d);((struct GBA*)c->board)->xgbaDevice=NULL;
}
int main(int argc,char **argv){
 int frozen=argc==7&&!strcmp(argv[6],"--diagnostic-frozen");int reproduced=argc==7&&!strcmp(argv[6],"--reproduced-intro");require(argc==6||frozen||reproduced,"HNS.gba HNS.sav Unbound.gba Unbound.sav output-dir [--diagnostic-frozen|--reproduced-intro]");
 const char *hs="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c";
 const char *us="eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7";
 const char *hfs="e3f7059b4349bfda4f1dbda0eb3e4c711ef63a8f661c1738bfd24aa478b88dd7";
 const char *ufs=frozen?"c45942d60ff62077894af3114351fe9e1c46f1d8178f3d0133c03e447bf9ab4f":reproduced?"70261ae655a7ccb09a0dbc7a28f67061c111e47d403277ab31b2ce0183aee3ff":"45adf5519135e889d9f5ca2b384714afbd6127a9ded033e23cb8cb2f1a244b01";
 uint8_t *h=checked(argv[1],32u<<20,hs),hd[32];free(checked(argv[2],131072,hfs));XgbaProviderSha256(h,32u<<20,hd);
 mColor *hl=calloc(240*160,sizeof(mColor));require(hl!=NULL,"source LCD");
 mLogSetDefaultLogger(&trip_logger);struct mCore *source=mount(h,32u<<20,argv[2],hl);
 source->rtc.override=RTC_FIXED;source->rtc.value=1797991200000LL;struct XgbaGbaDevice a;arm(&a,source,"hns-borrius",hd,1u<<4,1);
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);capture(argv[5],"hns-cold",hl);
 for(int i=0;i<4;i++)tap(source,1,180);for(int i=0;i<3;i++)tap(source,128,25);capture(argv[5],"borrius-selected",hl);tap(source,1,120);tap(source,1,120);
 take(&a,source,hd,4,1);capture(argv[5],"hns-suspended",hl);
 size_t sz=source->stateSize(source);uint8_t *p=malloc(sz),*q=malloc(sz);require(p&&q&&source->saveState(source,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd);
 uint8_t *u=checked(argv[3],32u<<20,us),ud[32];free(checked(argv[4],131072,ufs));XgbaProviderSha256(u,32u<<20,ud);
 mColor *ul=calloc(240*160,sizeof(mColor));require(ul!=NULL,"Unbound LCD");
 struct mCore *dest=mount(u,32u<<20,argv[4],ul);dest->rtc.override=RTC_FIXED;dest->rtc.value=1797991200000LL;struct XgbaGbaDevice d;arm(&d,dest,"unbound-johto",ud,1u<<7,2);
 run(dest,0,1000);tap(dest,8,90);tap(dest,1,180);tap(dest,1,180);run(dest,0,180);capture(argv[5],"unbound-native-cold",ul);
 if(frozen){run(dest,16,16);run(dest,0,20);tap(dest,64,20);capture(argv[5],"frozen-front",ul);}
 tap(dest,1,180);capture(argv[5],"unbound-return-prompt",ul);tap(dest,1,180);capture(argv[5],"unbound-return-approved",ul);
 take(&d,dest,ud,7,2);
 require(source->saveState(source,q)&&!memcmp(p,q,sz),"suspended H&S changed");XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended H&S LCD changed");
 dest->deinit(dest);tap(source,1,120);capture(argv[5],"hns-returned",hl);source->deinit(source);
 free(checked(argv[2],131072,hfs));free(checked(argv[4],131072,ufs));free(h);free(u);free(hl);free(ul);free(p);free(q);
 puts(frozen?"PASS_NATIVE_UNBOUND_FROZEN_DIAGNOSTIC_RETURN outbound=4 return=7 source_suspended_exact=1 both_flash_unchanged=1":"PASS_NATIVE_UNBOUND_SHADOW_BASE_RETURN outbound=4 return=7 source_suspended_exact=1 both_flash_unchanged=1");return 0;
}
