/* Developer-only native return probe. Reuse the exact local first-trip
 * fixture and native core helpers. Only host-authorized route 7 is armed on
 * the source-derived FireRed cartridge. This is not a blanket ROM profile. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
static void init_route(struct XgbaGbaDevice *device,struct mCore *core,const char *id,const uint8_t sha[32],uint32_t mask,uint64_t gen){
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.lookup=deny_lookup,.read=deny_read};
 require(strlen(id)<sizeof(host.source_id),"route identity size");strcpy(host.source_id,id);memcpy(host.source_sha256,sha,32);
 require(!XgbaDeviceInit(device,&host,1,host.source_id,sha),"provider identity");((struct GBA*)core->board)->xgbaDevice=device;
 require(XgbaTardisArm(device,sha,mask,gen),"arm destination reviewed route");
}
static void coords(struct mCore *c,const char *label){
 unsigned j=c->busRead8(c,0x02021ccc+5),o=0x02021a8c+36*j;
 fprintf(stderr,"%s: object=%u x=%u y=%u facing=%u\n", label,j,c->busRead16(c,o+16)-7,c->busRead16(c,o+18)-7,c->busRead8(c,o+24)&15);
}
int main(int argc,char **argv){
 /* The caller supplies exact SHA and byte count from a reviewed local source
  * build, never arbitrary runtime acceptance. Native request is required. */
 require(argc==11,"HNS.gba HNS.sav FR-return.gba FR.sav FR-sha FR-size pallet.ppm phonebox.ppm prompt.ppm return.ppm");
 mLogSetDefaultLogger(&trip_logger);size_t fsize=strtoul(argv[6],NULL,10);require(fsize==(16u<<20) && !strcmp(argv[5],"22cafed80823645aff907faa14ec98dfed4f0cdda3c387277286c89a5a8aab87"),"exact reviewed FireRed source build identity");
 for(size_t i=0;i<64;i++)require((argv[5][i]>='0'&&argv[5][i]<='9')||(argv[5][i]>='a'&&argv[5][i]<='f'),"valid digest hex");
 const char *hsha="2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5";
 const char *hfsha="ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83",*ffsha="38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487";
 uint8_t *h=checked(argv[1],32u<<20,hsha),*f=checked(argv[3],fsize,argv[5]);free(checked(argv[2],131072,hfsha));free(checked(argv[4],131072,ffsha));
 uint8_t hd[32],fd[32];XgbaProviderSha256(h,32u<<20,hd);XgbaProviderSha256(f,fsize,fd);mColor *hl=calloc(240*160,sizeof(mColor)),*fl=calloc(240*160,sizeof(mColor));require(hl&&fl,"LCD allocation");
 struct mCore *source=mount(h,32u<<20,argv[2],hl);struct XgbaGbaDevice a;init_route(&a,source,"hns-return-test",hd,2,1);
 run(source,0,1500);run(source,8,8);run(source,0,90);run(source,1,8);run(source,0,180);
 run(source,64,12);run(source,0,100);run(source,128,14);run(source,0,180);run(source,0,100);run(source,128,17);run(source,0,24);run(source,16,47);run(source,0,30);run(source,64,1);run(source,0,12);run(source,1,8);run(source,0,100);
 for(int i=0;i<5;i++){run(source,1,8);run(source,0,100);}
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(&a,&q)&&q.target==1&&q.generation==1&&!memcmp(q.source_sha256,hd,32),"native outbound request");require(!XgbaTardisTake(&a,&q),"outbound take once");XgbaTardisDisarm(&a);((struct GBA*)source->board)->xgbaDevice=NULL;
 size_t n=source->stateSize(source);uint8_t *paused=malloc(n),*after=malloc(n);require(paused&&after&&source->saveState(source,paused),"paused source");
 struct mCore *dest=mount(f,fsize,argv[4],fl);struct XgbaGbaDevice d;init_route(&d,dest,"fr-return-test",fd,0x80,2);
 run(dest,0,1000);run(dest,8,1);run(dest,0,100);run(dest,1,1);run(dest,0,150);run(dest,8,8);run(dest,0,60);run(dest,1,8);run(dest,0,260);run(dest,1,1);run(dest,0,300);run(dest,2,1);run(dest,0,400);
 /* Old native saves cache object-event templates; enter the house and
  * exit through the real door to reload the updated Pallet map. */
 run(dest,64,17);run(dest,0,180);run(dest,128,17);run(dest,0,180);ppm(argv[7],fl);
 /* Reviewed Pallet starting point (6,8). Approach the new object at (10,9). */
 coords(dest,"initial");run(dest,128,17);run(dest,0,30);coords(dest,"down");run(dest,16,47);run(dest,0,30);coords(dest,"right");run(dest,16,16);run(dest,0,30);coords(dest,"right-one");run(dest,64,8);run(dest,0,30);coords(dest,"facing");ppm(argv[8],fl);
 run(dest,1,8);run(dest,0,100);run(dest,1,8);run(dest,0,120);ppm(argv[9],fl);
 for(int i=0;i<3;i++){run(dest,1,8);run(dest,0,120);}
 require(XgbaTardisTake(&d,&q)&&q.target==7&&q.generation==2&&!memcmp(q.source_sha256,fd,32),"authenticated native Home Johto request");require(!XgbaTardisTake(&d,&q),"return take once");XgbaTardisDisarm(&d);((struct GBA*)dest->board)->xgbaDevice=NULL;
 require(source->saveState(source,after)&&!memcmp(paused,after,n),"suspended H&S state changed");dest->deinit(dest);
 run(source,1,8);run(source,0,100);ppm(argv[10],hl);expect_scene(hl,72,30,145,115,"3aa10c3ebb96cfb96d4ab8973707081058cb38c734e87592118e5d957ca74443");source->deinit(source);
 free(checked(argv[2],131072,hfsha));free(checked(argv[4],131072,ffsha));free(h);free(f);free(hl);free(fl);free(paused);free(after);
 puts("PASS_NATIVE_TARDIS_RETURN outbound_guest=1 home_guest=1 source_state_unchanged=1 flash_unchanged=1 party_migration=0 shared_mutation=0");return 0;
}
