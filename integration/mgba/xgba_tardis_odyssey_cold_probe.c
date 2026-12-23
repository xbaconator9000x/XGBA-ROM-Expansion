/* Native Save-backed Odyssey route5 -> route7 acceptance. The Odyssey
 * Flash seed was made using its Save UI after a diagnostic test-door entry.
 * Neither the diagnostic cartridge nor a destination savestate is mounted. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
static void capture(const char *dir,const char *name,const mColor *lcd){
 char p[4096];require(snprintf(p,sizeof(p),"%s/%s.ppm",dir,name)<(int)sizeof(p),"capture path");ppm(p,lcd);
}
static void arm(struct XgbaGbaDevice *d,struct mCore *c,const char *id,const uint8_t sha[32],unsigned mask,uint64_t gen){
 struct XgbaMgbaProviderV1 h={.abi_version=1,.struct_size=sizeof(h),.lookup=deny_lookup,.read=deny_read};
 require(strlen(id)<sizeof(h.source_id),"identity size");strcpy(h.source_id,id);
 memcpy(h.source_sha256,sha,32);
 require(!XgbaDeviceInit(d,&h,1,h.source_id,sha),"provider init");
 ((struct GBA*)c->board)->xgbaDevice=d;require(XgbaTardisArm(d,sha,mask,gen),"arm route");
}
static void tap(struct mCore *c,unsigned key,unsigned idle){run(c,key,1);run(c,0,idle);}
static void take(struct XgbaGbaDevice *d,struct mCore *c,const uint8_t sha[32],unsigned target,unsigned generation){
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(d,&q)&&q.target==target&&q.generation==generation&&!memcmp(q.source_sha256,sha,32),"authenticated guest transfer");
 require(!XgbaTardisTake(d,&q),"request consumed exactly once");XgbaTardisDisarm(d);((struct GBA*)c->board)->xgbaDevice=NULL;
}
static void require_xy(struct mCore *c,unsigned x,unsigned y,unsigned group,unsigned map,unsigned layout){
 unsigned p=c->busRead32(c,0x03005008);
 require(p>=0x02000000&&p<=0x0203fff8&&!(p&3u),"native saveblock pointer");
 fprintf(stderr,"Odyssey native x=%u y=%u map=%u:%u layout=%08x\n",c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5),c->busRead32(c,0x02036dfc));
 require(c->busRead16(c,p)==x&&c->busRead16(c,p+2)==y&&c->busRead8(c,p+4)==group&&c->busRead8(c,p+5)==map&&c->busRead32(c,0x02036dfc)==layout,"native arrival tile");
}
static void step_y(struct mCore *c,unsigned key,unsigned current,unsigned target){
 /* Face-and-step can consume more than one native key frame after Continue.
  * Stop holding as soon as the game updates its own map coordinate. */
 for(unsigned frame=0;frame<32;frame++){
  const unsigned save=c->busRead32(c,0x03005008);
  unsigned y=c->busRead16(c,save+2);
  if(y==target){run(c,0,30);return;}
  require(y==current,"native step passed expected tile");
  run(c,key,1);
 }
 require(0,"native step stalled");
}
int main(int argc,char **argv){
 require(argc==6,"HNS.gba copied-HNS.sav Odyssey-return.gba copied-Odyssey.sav output-dir");
 const char *hs="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c";
 const char *hfs="729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424";
 const char *ods="538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f";
 const char *odst="65eb54b0e2ab89631b4440c5a5d695c34c5c397e0e42f4c7d20e46459fd00406";
 uint8_t *h=checked(argv[1],32u<<20,hs),hd[32];uint8_t *hf=checked(argv[2],131072,hfs);
 uint8_t *od=checked(argv[3],32u<<20,ods),idd[32];uint8_t *oflash=checked(argv[4],131072,odst);
 XgbaProviderSha256(h,32u<<20,hd);XgbaProviderSha256(od,32u<<20,idd);
 static mColor hl[240*160],dl[240*160];
 mLogSetDefaultLogger(&trip_logger);struct mCore *src=mount(h,32u<<20,argv[2],hl);
 src->rtc.override=RTC_FIXED;src->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;arm(&a,src,"hns-odyssey",hd,1u<<5,1);
 run(src,0,1500);run(src,8,8);run(src,0,90);run(src,1,8);run(src,0,180);
 for(int i=0;i<4;i++)tap(src,1,180);
 for(int i=0;i<4;i++)tap(src,128,20);
 capture(argv[5],"hns-talrega-selected",hl);
 tap(src,1,120);tap(src,1,120);
 take(&a,src,hd,5,1);
 capture(argv[5],"hns-suspended",hl);
 size_t sz=src->stateSize(src);uint8_t *p=malloc(sz),*q=malloc(sz);require(p&&q&&src->saveState(src,p),"source pause state");
 uint8_t lcd[32],lcd2[32];XgbaProviderSha256((const uint8_t*)hl,sizeof(hl),lcd);
 struct mCore *dst=mount(od,32u<<20,argv[4],dl);
 dst->rtc.override=RTC_FIXED;dst->rtc.value=1797991200000LL;
 struct XgbaGbaDevice d;arm(&d,dst,"odyssey-hns",idd,1u<<7,2);
 run(dst,0,1500);run(dst,8,8);run(dst,0,90);run(dst,1,8);run(dst,0,200);
 capture(argv[5],"odyssey-cold-continue-menu",dl);
 run(dst,1,8);run(dst,0,200);
 require_xy(dst,14,15,3,7,0x087bb25c);
 capture(argv[5],"odyssey-cold-native-approach",dl);
 step_y(dst,128,15,16);require_xy(dst,14,16,3,7,0x087bb25c);
 capture(argv[5],"odyssey-native-control",dl);
 step_y(dst,64,16,15);require_xy(dst,14,15,3,7,0x087bb25c);
 run(dst,64,8);run(dst,0,30);
 require_xy(dst,14,15,3,7,0x087bb25c);capture(argv[5],"odyssey-facing-phonebox",dl);
 run(dst,1,8);run(dst,0,120);capture(argv[5],"odyssey-return-prompt",dl);
 run(dst,1,8);run(dst,0,160);take(&d,dst,idd,7,2);capture(argv[5],"odyssey-return-accepted",dl);
 require(src->saveState(src,q)&&!memcmp(p,q,sz),"suspended New Bark CPU/PPU changed");
 XgbaProviderSha256((const uint8_t*)hl,sizeof(hl),lcd2);require(!memcmp(lcd,lcd2,32),"suspended New Bark LCD changed");
 void *flash=NULL;size_t fs=src->savedataClone(src,&flash);require(fs==131072&&flash&&!memcmp(flash,hf,fs),"Heart and Soul Flash changed");free(flash);
 flash=NULL;fs=dst->savedataClone(dst,&flash);require(fs==131072&&flash&&!memcmp(flash,oflash,fs),"Odyssey Flash changed");free(flash);
 dst->deinit(dst);tap(src,1,120);tap(src,16,40);
 capture(argv[5],"hns-return-control",hl);
 XgbaProviderSha256((const uint8_t*)hl,sizeof(hl),lcd2);require(memcmp(lcd,lcd2,32)!=0,"source accepted native control");
 src->deinit(src);free(h);free(od);free(hf);free(oflash);free(p);free(q);
 puts("PASS_ODYSSEY_COLD_FLASH_ROUNDTRIP outbound=5 return=7 native_local=3:7,14:15 authenticated_once=1 source_state_unchanged=1 both_flash_exact=1 shared_writes=0");
 return 0;
}
