/* Exact guest-directed H&S -> Emerald Expansion -> H&S test.
 * Both native campaigns remain mounted in the same mGBA process, but only
 * the active core executes. No ROM/Flash or unsupported profiles shipped. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
static void init_route(struct XgbaGbaDevice *device,struct mCore *core,const char *id,const uint8_t sha[32],uint32_t mask,uint64_t gen){
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.lookup=deny_lookup,.read=deny_read};
 require(strlen(id)<sizeof(host.source_id),"route identity size");strcpy(host.source_id,id);memcpy(host.source_sha256,sha,32);
 require(!XgbaDeviceInit(device,&host,1,host.source_id,sha),"provider identity");((struct GBA*)core->board)->xgbaDevice=device;
 require(XgbaTardisArm(device,sha,mask,gen),"arm reviewed guest route");
}
static void capture(const char *dir,const char *name,const mColor *lcd){char p[4096];require(snprintf(p,sizeof(p),"%s/%s.ppm",dir,name)<(int)sizeof(p),"capture path");ppm(p,lcd);}
int main(int argc,char **argv){
 int shared=argc==7&&!strcmp(argv[6],"--shared-potion-tm");int scout=argc==7&&!strcmp(argv[6],"scout");require(argc==6 || shared || scout,"HNS.gba HNS.sav EE.gba EE.sav capture-dir [scout|--shared-potion-tm]");
 const char *hsha="b81f9eeb990bf6152d80807012c1fd73b68dba687485969712147005befba4cc";
 const char *hfsha=shared?"80866c3eb93d90a609730611a3748645966b48727ed6dc5cd82bdc6b1b1bcd98":"ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83";
 const char *efsha=shared?"e99ec4be4912f145f78a60ad20bd5b2f33f6c7ca844de756de3aff9e3132a0e3":"a9b272953f812ccbdf077ef72092710b6c69fd4c62471b0efbe30bc31b851096";
 uint8_t *h=checked(argv[1],32u<<20,hsha),hd[32];free(checked(argv[2],131072,hfsha));XgbaProviderSha256(h,32u<<20,hd);
 mColor *hl=calloc(240*160,sizeof(mColor));require(hl!=NULL,"native LCD allocation");mLogSetDefaultLogger(&trip_logger);
 struct mCore *source=mount(h,32u<<20,argv[2],hl);source->rtc.override=RTC_FIXED;source->rtc.value=1797991200000LL;
 struct XgbaGbaDevice a;init_route(&a,source,"hns-past-hoenn",hd,1u<<2,1);
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);
 run(source,64,12);run(source,0,100);run(source,128,14);run(source,0,180);run(source,0,100);run(source,128,17);run(source,0,24);run(source,16,47);run(source,0,30);run(source,64,1);run(source,0,12);run(source,1,8);run(source,0,100);
 if(scout){for(int i=0;i<5;i++){char n[20];snprintf(n,sizeof(n),"hns-menu-%d",i);capture(argv[5],n,hl);run(source,1,8);run(source,0,100);}source->deinit(source);free(h);free(hl);return 0;}
 /* Three A presses reach the destination list; Down picks the second row. */
 for(int i=0;i<3;i++){run(source,1,8);run(source,0,100);}
 run(source,128,1);run(source,0,20);capture(argv[5],"hoenn-selected",hl);
 run(source,1,8);run(source,0,100);run(source,1,8);run(source,0,120);
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(&a,&q)&&q.target==2&&q.generation==1&&!memcmp(q.source_sha256,hd,32),"authenticated native Past Hoenn request");require(!XgbaTardisTake(&a,&q),"outbound take once");XgbaTardisDisarm(&a);((struct GBA*)source->board)->xgbaDevice=NULL;
 capture(argv[5],"hns-paused",hl);
 size_t n=source->stateSize(source);uint8_t *paused=malloc(n),*after=malloc(n);require(paused&&after&&source->saveState(source,paused),"native H&S suspended state");
 uint8_t lcd_before[32],lcd_after[32];XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd_before);
 const char *esha="aeb8682cfadacfdd9db9395a4140f6b75141e1bf8573b337a97e2cf39ce37dc1";
 uint8_t *e=checked(argv[3],32u<<20,esha),ed[32];free(checked(argv[4],131072,efsha));XgbaProviderSha256(e,32u<<20,ed);
 mColor *el=calloc(240*160,sizeof(mColor));require(el!=NULL,"native Emerald LCD");
 struct mCore *dest=mount(e,32u<<20,argv[4],el);dest->rtc.override=RTC_FIXED;dest->rtc.value=1797991200000LL;struct XgbaGbaDevice d;init_route(&d,dest,"emerald-home-johto",ed,1u<<7,2);
 run(dest,0,1000);run(dest,8,1);run(dest,0,100);run(dest,1,1);run(dest,0,150);
 run(dest,1,1);run(dest,0,150);run(dest,1,1);run(dest,0,300);capture(argv[5],"littleroot-continue",el);
 /* Old Flash caches the event list. A real house entry/exit reloads it. */
 run(dest,64,17);run(dest,0,180);capture(argv[5],"house-enter",el);
 run(dest,128,17);run(dest,0,180);capture(argv[5],"littleroot-reload",el);if(!shared)expect_scene(el,174,36,194,72,"171c7ce1e89b42d81a68b730b359061411fb9481aba4e7177132b1186d9a80a2");
 if(shared){
  /* Genuine native menu Potion and TM35 use in the staged EE campaign. */
  run(dest,8,1);run(dest,0,100);run(dest,128,1);run(dest,0,20);run(dest,1,1);run(dest,0,180);capture(argv[5],"hoenn-bag-potion",el);
  run(dest,1,1);run(dest,0,120);run(dest,1,1);run(dest,0,120);run(dest,1,1);run(dest,0,240);capture(argv[5],"hoenn-healed",el);
  run(dest,1,1);run(dest,0,180);run(dest,16,1);run(dest,0,100);run(dest,16,1);run(dest,0,100);capture(argv[5],"hoenn-tm35",el);
  run(dest,1,1);run(dest,0,120);for(int i=0;i<6;i++){run(dest,1,1);run(dest,0,180);}capture(argv[5],"hoenn-tm-learned",el);
  run(dest,1,1);run(dest,0,180);capture(argv[5],"hoenn-tm-empty",el);run(dest,2,1);run(dest,0,180);
  run(dest,128,1);run(dest,0,20);run(dest,128,1);run(dest,0,20);run(dest,1,1);run(dest,0,180);
  run(dest,1,1);run(dest,0,180);run(dest,1,1);run(dest,0,180);run(dest,1,1);run(dest,0,600);run(dest,0,600);
  capture(argv[5],"hoenn-saved",el);
 }
 /* Approach phonebox from south at x9 y9. */
 run(dest,16,64);run(dest,0,30);run(dest,64,1);run(dest,0,30);capture(argv[5],"littleroot-phonebox",el);
 run(dest,1,8);run(dest,0,100);run(dest,1,8);run(dest,0,120);capture(argv[5],"littleroot-prompt",el);
 for(int i=0;i<3;i++){run(dest,1,8);run(dest,0,120);}
 require(XgbaTardisTake(&d,&q)&&q.target==7&&q.generation==2&&!memcmp(q.source_sha256,ed,32),"authenticated native Hoenn-to-Johto request");require(!XgbaTardisTake(&d,&q),"return take once");XgbaTardisDisarm(&d);((struct GBA*)dest->board)->xgbaDevice=NULL;
 require(source->saveState(source,after)&&!memcmp(paused,after,n),"suspended H&S state changed");XgbaProviderSha256((const uint8_t*)hl,240*160*sizeof(mColor),lcd_after);require(!memcmp(lcd_before,lcd_after,32),"suspended H&S LCD changed");
 dest->deinit(dest);if(!shared){run(source,1,8);run(source,0,100);capture(argv[5],"hns-return",hl);expect_scene(hl,127,36,145,70,"6523928ad3ad69067eb191f2ddfcff112abf44424bea1c4773b50b46b82dbb27");
 run(source,32,16);run(source,0,30);capture(argv[5],"hns-return-clear",hl);}else capture(argv[5],"hns-paused-return",hl);
 source->deinit(source);free(checked(argv[2],131072,hfsha));if(!shared)free(checked(argv[4],131072,efsha));free(h);free(e);free(hl);free(el);free(paused);free(after);
 if(shared)puts("PASS_NATIVE_TARDIS_HOENN_SHARED_STAGED outbound=1 return=1 source_unchanged=1 native_mutation_candidate=1");else puts("PASS_NATIVE_TARDIS_HOENN_RETURN outbound=1 native_hoenn=1 return=1 source_state_unchanged=1 both_flash_unchanged=1 visible_art=1 party_migration=0");return 0;
}
