/* Native guest-directed route test and restricted fictional Potion witness.
 * Exact local source and destination inputs, no ROMs/Flash shipped.
 * H&S is paused while a real FireRed cartridge runs inside the same process.
 * Host-only return remains diagnostic until FireRed has a native return object.
 * Shared mode closes stale H&S state; wrapper cold-remounts reconciled Flash.
 */
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <mgba-util/image.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "xgba_mgba_device.h"
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
static void trip_log(struct mLogger *logger,int category,enum mLogLevel level,const char *format,va_list args){
 (void)logger;(void)category;if(level&(mLOG_FATAL|mLOG_ERROR)){vfprintf(stderr,format,args);fputc('\n',stderr);}
}
static struct mLogger trip_logger={.log=trip_log,.filter=NULL};
static void require(int ok,const char *why){if(!ok){fprintf(stderr,"TARDIS first trip: %s\n",why);exit(2);}}
static int deny_lookup(void *c,const char *id,uint64_t *n,uint8_t sha[32]){(void)c;(void)id;(void)n;(void)sha;return -1;}
static int deny_read(void *c,const char *id,uint8_t *buf,size_t n,size_t *got){(void)c;(void)id;(void)buf;(void)n;(void)got;return -1;}
static unsigned nib(char c){return c>='0'&&c<='9'?c-'0':c-'a'+10;}
static uint8_t *checked(const char *path,size_t size,const char *hex){
 FILE *f=fopen(path,"rb");require(f!=NULL,"local input missing");
 uint8_t *b=malloc(size);require(b&&fread(b,1,size,f)==size&&fgetc(f)==EOF,"input size mismatch");fclose(f);
 uint8_t digest[32];XgbaProviderSha256(b,size,digest);
 for(int i=0;i<32;i++)require(digest[i]==((nib(hex[i*2])<<4)|nib(hex[i*2+1])),"input SHA mismatch");
 return b;
}
static void run(struct mCore *c,unsigned keys,unsigned frames){c->setKeys(c,keys);while(frames--)c->runFrame(c);c->setKeys(c,0);}
static struct mCore *mount(const uint8_t *rom,size_t n,const char *flash,mColor *lcd){
 struct mCore *c=GBACoreCreate();require(c&&c->init(c),"mGBA core init");
 c->setVideoBuffer(c,lcd,240);mCoreInitConfig(c,NULL);
 struct VFile *vf=VFileFromConstMemory(rom,n);require(vf&&c->loadROM(c,vf),"mount exact native ROM");
 require(mCoreLoadSaveFile(c,flash,false),"mount copied native Flash");c->reset(c);return c;
}
static void rgb(mColor color,uint8_t *out){
 unsigned c=color;
#if defined(COLOR_16_BIT)
 out[0]=(c&31)*255/31;
#if defined(COLOR_5_6_5)
 out[1]=((c>>5)&63)*255/63;out[2]=((c>>11)&31)*255/31;
#else
 out[1]=((c>>5)&31)*255/31;out[2]=((c>>10)&31)*255/31;
#endif
#else
 out[0]=c&255;out[1]=(c>>8)&255;out[2]=(c>>16)&255;
#endif
}
static void frame_digest(const mColor *lcd,unsigned x0,unsigned y0,unsigned x1,unsigned y1,uint8_t digest[32]){
 uint8_t buf[240*160*3];size_t n=0;
 for(unsigned y=y0;y<y1;y++)for(unsigned x=x0;x<x1;x++){rgb(lcd[y*240+x],buf+n);n+=3;}
 XgbaProviderSha256(buf,n,digest);
}
static void expect_scene(const mColor *lcd,unsigned x0,unsigned y0,unsigned x1,unsigned y1,const char *hex){
 uint8_t digest[32];frame_digest(lcd,x0,y0,x1,y1,digest);
 for(int i=0;i<32;i++)require(digest[i]==((nib(hex[i*2])<<4)|nib(hex[i*2+1])),"native scene oracle mismatch");
}
static void ppm(const char *name,const mColor *lcd){
 FILE *f=fopen(name,"wbx");require(f!=NULL,"new local capture required");
 fprintf(f,"P6\n240 160\n255\n");
 for(unsigned i=0;i<240*160;i++){uint8_t color[3];rgb(lcd[i],color);require(fwrite(color,1,3,f)==3,"capture write");}
 require(fclose(f)==0,"capture close");
}
int main(int argc,char **argv){
 mLogSetDefaultLogger(&trip_logger);
 const int shared=argc==9 && !strcmp(argv[7],"--shared-potion");
 require(argc==7||shared,"usage: HNS.gba copied-HNS.sav FireRed.gba copied-FR.sav output-FR.ppm output-return.ppm [--shared-potion output-Bag.ppm]");
 /* Only the independently reviewed staged fictional trainer/Potion image is accepted.
  * The wrapper verifies native post-save semantics and atomically reconciles H&S. */
 const char *hns_sha="2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5";
 const char *fr_sha="3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac";
 const char *hns_flash="ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83";
 const char *fr_flash=shared?"ffa57c05cb172423dd1435e01cb6c2bd2edc341c1dc5e9c9bb3ba8b02996a743":"38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487";
 uint8_t *hns=checked(argv[1],32u<<20,hns_sha),*fr=checked(argv[3],16u<<20,fr_sha);
 uint8_t *h_before=checked(argv[2],131072,hns_flash),*f_before=checked(argv[4],131072,fr_flash);
 uint8_t digest[32];XgbaProviderSha256(hns,32u<<20,digest);
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.lookup=deny_lookup,.read=deny_read};
 strcpy(host.source_id,"hns-tardis-trip-test");memcpy(host.source_sha256,digest,32);
 struct XgbaGbaDevice device;require(!XgbaDeviceInit(&device,&host,1,host.source_id,digest),"provider identity");
 mColor *h_lcd=calloc(240*160,sizeof(mColor)),*f_lcd=calloc(240*160,sizeof(mColor));
 require(h_lcd&&f_lcd,"native LCD buffers");
 struct mCore *source=mount(hns,32u<<20,argv[2],h_lcd);
 struct GBA *gba=source->board;require(gba!=NULL,"source board");gba->xgbaDevice=&device;
 require(XgbaTardisArm(&device,digest,2,1),"armed reviewed fixture route one");
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);
 run(source,64,12);run(source,0,100);run(source,128,14);run(source,0,180);
 run(source,0,100);run(source,128,17);run(source,0,24);run(source,16,47);run(source,0,30);run(source,64,1);run(source,0,12);run(source,1,8);run(source,0,100);
 for(int i=0;i<3;i++){run(source,1,8);run(source,0,100);}
 run(source,1,8);run(source,0,100);run(source,1,8);run(source,0,100);
 struct XgbaTardisRequest request={0};
 require(XgbaTardisTake(&device,&request)&&request.generation==1&&request.target==1&&!memcmp(request.source_sha256,digest,32),"authenticated guest Past Kanto request");
 require(!XgbaTardisTake(&device,&request),"take once");
 XgbaTardisDisarm(&device);gba->xgbaDevice=NULL;
 size_t n=source->stateSize(source);uint8_t *paused=malloc(n),*after=malloc(n);
 require(paused&&after&&source->saveState(source,paused),"suspend native H&S state");
 uint8_t lcd_before[32],lcd_after[32];XgbaProviderSha256((const uint8_t *)h_lcd,240*160*sizeof(mColor),lcd_before);
 /* The only mount call for FireRed is after the guest request passed. */
 struct mCore *dest=mount(fr,16u<<20,argv[4],f_lcd);
 run(dest,0,1000);run(dest,8,1);run(dest,0,100);run(dest,1,1);run(dest,0,150);
 run(dest,8,8);run(dest,0,60);run(dest,1,8);run(dest,0,260);
 if(shared)expect_scene(f_lcd,20,24,150,43,"f11f04b60b8072b5f230ba1a817fc5874e284667d06f0d7d75b084ce93c91473");
 run(dest,1,1);run(dest,0,300);run(dest,2,1);run(dest,0,400);
 expect_scene(f_lcd,0,0,240,108,"593186b54a821017b562b16ae3546b21c5c85dc30fd299ae6a18e88219b881fe");
 ppm(argv[5],f_lcd);
 /* Verify movement from the confirmed outdoors landing, not a title/recap. */
 uint8_t landed[32],moved[32];frame_digest(f_lcd,70,35,151,108,landed);
 if(shared){
  /* The original guest UI owns the operation: Start / Bag / Potion / Toss.
   * Save via the actual menu, not direct writes to FireRed's working RAM. */
  run(dest,8,8);run(dest,0,40);run(dest,1,8);run(dest,0,80);
  expect_scene(f_lcd,92,0,240,64,"c5347d69c5ce5e2a3b2ef1a2447c0a5c7647357a88b4709ee8897071444abb63");
  ppm(argv[8],f_lcd);
  run(dest,0,1);run(dest,1,1);run(dest,0,40);run(dest,0,1);run(dest,128,1);run(dest,0,12);run(dest,128,1);run(dest,0,12);run(dest,1,1);run(dest,0,60);run(dest,1,1);run(dest,0,120);run(dest,1,1);run(dest,0,120);
  expect_scene(f_lcd,92,0,240,64,"836429079ec7349daaf340d13d47238fb0b4bbb3fb22548381846d71afb021aa");
  run(dest,2,1);run(dest,0,120);run(dest,128,1);run(dest,0,12);run(dest,128,1);run(dest,0,12);
  run(dest,1,1);run(dest,0,150);run(dest,1,1);run(dest,0,180);run(dest,1,1);run(dest,0,800);run(dest,1,1);run(dest,0,1600);
 }else{
  run(dest,128,17);run(dest,0,30);
  frame_digest(f_lcd,70,35,151,108,moved);
  require(memcmp(landed,moved,32)!=0,"destination D-pad did not alter static scene");
 }
 /* A native H&S core was paused, not run, during the destination session. */
 require(source->saveState(source,after)&&!memcmp(paused,after,n),"source CPU/PPU/RAM changed during FireRed");
 XgbaProviderSha256((const uint8_t *)h_lcd,240*160*sizeof(mColor),lcd_after);
 require(!memcmp(lcd_before,lcd_after,32),"source LCD changed during FireRed");
 dest->deinit(dest);
 if(shared){
  /* Never resume stale live H&S RAM after a cross-game item transaction.
   * Capture the still-suspended request scene; the wrapper cold-remounts
   * reconciled Flash in a new process after validating FireRed's real save. */
  ppm(argv[6],h_lcd);
 }else{
  run(source,1,8);run(source,0,100);expect_scene(h_lcd,72,30,145,115,"b76038fcf1f492ce8fdf97a13090596854ca3baff54e574f2085bc610cba36f5");ppm(argv[6],h_lcd);
 }
 source->deinit(source);
 free(checked(argv[2],131072,hns_flash));if(!shared)free(checked(argv[4],131072,fr_flash));
 free(h_before);free(f_before);free(paused);free(after);free(h_lcd);free(f_lcd);free(hns);free(fr);
 if(shared)puts("PASS_NATIVE_TARDIS_SHARED_MOUNT guest_mount=1 pallet_landing=1 bag_toss=1 source_state_unchanged=1 source_flash_unchanged=1 host_return=0");
 else puts("PASS_NATIVE_TARDIS_FIRST_TRIP guest_mount=1 pallet_landing=1 destination_control=1 source_state_unchanged=1 flash_unchanged=1 host_return=1 migration=0");
 return 0;
}
