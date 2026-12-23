/* Same process guest-driven EE -> FR -> EE proof. No H&S core is mounted.
 * Exact local ROM/Flash evidence only, no generalized transfer claim. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
static void arm(struct XgbaGbaDevice *d,struct mCore *c,const char *id,const uint8_t sha[32],uint32_t mask,uint64_t gen){
 struct XgbaMgbaProviderV1 h={.abi_version=1,.struct_size=sizeof(h),.lookup=deny_lookup,.read=deny_read};
 require(strlen(id)<sizeof(h.source_id),"source identity size");strcpy(h.source_id,id);memcpy(h.source_sha256,sha,32);
 require(!XgbaDeviceInit(d,&h,1,h.source_id,sha),"provider init");((struct GBA*)c->board)->xgbaDevice=d;require(XgbaTardisArm(d,sha,mask,gen),"guest ready mask");
}
static void capture(const char *dir,const char *name,const mColor *lcd){char p[4096];require(snprintf(p,sizeof(p),"%s/%s.ppm",dir,name)<(int)sizeof(p),"capture path");ppm(p,lcd);}
static void tap(struct mCore*c,unsigned k){run(c,k,1);run(c,0,120);}
int main(int argc,char **argv){
 require(argc==6||(argc==7&&(!strcmp(argv[6],"--negative")||!strcmp(argv[6],"--orange")||!strcmp(argv[6],"--muted"))),"EE.gba EE.sav FR.gba FR.sav output-dir [--negative|--orange|--muted]");
 int orange=argc==7&&!strcmp(argv[6],"--orange");int muted=argc==7&&!strcmp(argv[6],"--muted");
 const char *esh=muted?"a8f3ed0efc1919fefec81477857ada52a9f84c024c64fcdebcd3fa449f79c40e":orange?"b6d7deb079dd421943ae12cb955815d286438a92568eec59bd5e50887d1e7f70":"fcf389e92a3b8aeccb097e8852159b74874b76d7343c7816f2d337029d8319cf";
 const char *fsh=muted?"886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f":orange?"8e7b7b1319b8d5e988fc6463ed4917ab345ffe241beb42d716cb418445e7e38a":"19456f3b73fe97b92a5d0043c13436d1f77ed7c5a6c38ad8fffb2c02ed62e0dc";
 const char *esav="a9b272953f812ccbdf077ef72092710b6c69fd4c62471b0efbe30bc31b851096";
 const char *fsav="38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487";
 uint8_t *e=checked(argv[1],32u<<20,esh),*f=checked(argv[3],16u<<20,fsh),ed[32],fd[32];
 free(checked(argv[2],131072,esav));free(checked(argv[4],131072,fsav));
 XgbaProviderSha256(e,32u<<20,ed);XgbaProviderSha256(f,16u<<20,fd);
 mColor *el=calloc(240*160,sizeof(mColor)),*fl=calloc(240*160,sizeof(mColor));require(el&&fl,"LCD allocation");
 mLogSetDefaultLogger(&trip_logger);
 struct mCore *ee=mount(e,32u<<20,argv[2],el);ee->rtc.override=RTC_FIXED;ee->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,ee,"hoenn-direct",ed,1u<<1,1);
 run(ee,0,1000);run(ee,8,1);run(ee,0,100);run(ee,1,1);run(ee,0,150);run(ee,1,1);run(ee,0,150);run(ee,1,1);run(ee,0,300);
 run(ee,64,17);run(ee,0,180);run(ee,128,17);run(ee,0,180);capture(argv[5],"hoenn-reloaded",el);
 run(ee,16,64);run(ee,0,30);run(ee,64,1);run(ee,0,30);capture(argv[5],"hoenn-phonebox",el);
 tap(ee,1);capture(argv[5],"hoenn-intro",el);tap(ee,1);tap(ee,1);capture(argv[5],"hoenn-menu",el);
 if(argc==7&&!strcmp(argv[6],"--negative")){
  tap(ee,128);capture(argv[5],"unarmed-future-kanto",el);tap(ee,1);tap(ee,1);capture(argv[5],"unavailable-message",el);
  struct XgbaTardisRequest reject={0};require(!XgbaTardisTake(&a,&reject),"unreviewed destination must refuse");
  tap(ee,1);tap(ee,1);tap(ee,1);tap(ee,1);tap(ee,1);capture(argv[5],"cancel-menu",el);tap(ee,2);capture(argv[5],"cancel-ended",el);
  require(!XgbaTardisTake(&a,&reject),"menu cancel must refuse");XgbaTardisDisarm(&a);((struct GBA*)ee->board)->xgbaDevice=NULL;ee->deinit(ee);
  free(checked(argv[2],131072,esav));free(checked(argv[4],131072,fsav));free(e);free(f);free(el);free(fl);puts("PASS_NATIVE_DIRECT_UNAVAILABLE_AND_CANCEL");return 0;
 }
 tap(ee,1);capture(argv[5],"hoenn-confirm",el);tap(ee,1);
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(&a,&q)&&q.target==1&&q.generation==1&&!memcmp(q.source_sha256,ed,32),"direct Hoenn to Kanto guest request");require(!XgbaTardisTake(&a,&q),"take outbound once");
 XgbaTardisDisarm(&a);((struct GBA*)ee->board)->xgbaDevice=NULL;
 size_t n=ee->stateSize(ee);uint8_t *pause=malloc(n),*after=malloc(n),lcd[32],lcd2[32];require(pause&&after&&ee->saveState(ee,pause),"pause Hoenn");
 XgbaProviderSha256((uint8_t*)el,240*160*sizeof(mColor),lcd);capture(argv[5],"hoenn-suspended",el);
 struct mCore *fr=mount(f,16u<<20,argv[4],fl);fr->rtc.override=RTC_FIXED;fr->rtc.value=1797991200000LL;struct XgbaGbaDevice d;arm(&d,fr,"kanto-direct",fd,1u<<2,2);
 run(fr,0,1000);run(fr,8,1);run(fr,0,100);run(fr,1,1);run(fr,0,150);run(fr,8,8);run(fr,0,60);run(fr,1,8);run(fr,0,260);run(fr,1,1);run(fr,0,300);run(fr,2,1);run(fr,0,400);
 capture(argv[5],"kanto-arrival",fl);
 run(fr,64,17);run(fr,0,180);run(fr,128,17);run(fr,0,180);capture(argv[5],"kanto-reloaded",fl);
 run(fr,128,17);run(fr,0,30);run(fr,16,47);run(fr,0,30);run(fr,16,16);run(fr,0,30);run(fr,64,8);run(fr,0,30);capture(argv[5],"kanto-phonebox",fl);
 tap(fr,1);capture(argv[5],"kanto-intro",fl);tap(fr,1);tap(fr,1);capture(argv[5],"kanto-menu",fl);
 tap(fr,1);capture(argv[5],"kanto-confirm",fl);tap(fr,1);
 require(XgbaTardisTake(&d,&q)&&q.target==2&&q.generation==2&&!memcmp(q.source_sha256,fd,32),"direct Kanto to Hoenn guest request");require(!XgbaTardisTake(&d,&q),"take return once");
 XgbaTardisDisarm(&d);((struct GBA*)fr->board)->xgbaDevice=NULL;
 require(ee->saveState(ee,after)&&!memcmp(pause,after,n),"suspended Hoenn state unchanged");XgbaProviderSha256((uint8_t*)el,240*160*sizeof(mColor),lcd2);require(!memcmp(lcd,lcd2,32),"suspended Hoenn LCD unchanged");
 fr->deinit(fr);tap(ee,1);capture(argv[5],"hoenn-returned",el);ee->deinit(ee);
 free(checked(argv[2],131072,esav));free(checked(argv[4],131072,fsav));free(e);free(f);free(el);free(fl);free(pause);free(after);
 puts("PASS_NATIVE_DIRECT_HOENN_KANTO_ROUNDTRIP from=2 to=1 return=2 johto_mounts=0 native_guest=2 exact_suspended_state=1 both_flash_unchanged=1");return 0;
}
