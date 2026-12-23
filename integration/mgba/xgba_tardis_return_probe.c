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
static uint8_t *checked_hns_art(const char *path,const char *old,int shared){
 if(!shared)return checked(path,32u<<20,old);
 FILE *f=fopen(path,"rb");require(f!=NULL,"local H&S input missing");uint8_t *b=malloc(32u<<20);
 require(b&&fread(b,1,32u<<20,f)==(32u<<20)&&fgetc(f)==EOF,"H&S size mismatch");fclose(f);
 uint8_t digest[32];XgbaProviderSha256(b,32u<<20,digest);const char *next="8ab9caf771a6d44972b182726c15cbc83e89b6d41847789e2daf4b390cd88b11";
 const char *tall="b81f9eeb990bf6152d80807012c1fd73b68dba687485969712147005befba4cc";int ov=1,nv=1,tv=1;for(int i=0;i<32;i++){ov&=digest[i]==((nib(old[2*i])<<4)|nib(old[2*i+1]));nv&=digest[i]==((nib(next[2*i])<<4)|nib(next[2*i+1]));tv&=digest[i]==((nib(tall[2*i])<<4)|nib(tall[2*i+1]));}
 require(ov||nv||tv,"Unreviewed H&S art build");return b;
}
int main(int argc,char **argv){
 /* The caller supplies exact SHA and byte count from a reviewed local source
  * build, never arbitrary runtime acceptance. Native request is required. */
 const int shared=argc==14&&!strcmp(argv[11],"--party-potion");require(argc==11 || shared,"HNS.gba HNS.sav FR-return.gba FR.sav FR-sha FR-size pallet.ppm phonebox.ppm prompt.ppm return.ppm [--party-potion bag.ppm healed.ppm]");
 mLogSetDefaultLogger(&trip_logger);size_t fsize=strtoul(argv[6],NULL,10);require(fsize==(16u<<20) && (!strcmp(argv[5],"22cafed80823645aff907faa14ec98dfed4f0cdda3c387277286c89a5a8aab87")||(shared&&!strcmp(argv[5],"a4c63532c555e9d1549de948fd673860f6d5483af9500bfba1cee4633f3330c2"))),"exact reviewed FireRed source build identity");
 for(size_t i=0;i<64;i++)require((argv[5][i]>='0'&&argv[5][i]<='9')||(argv[5][i]>='a'&&argv[5][i]<='f'),"valid digest hex");
 const char *hsha="2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5";
 const char *hfsha=shared?"a048cfd086e5dcbfab32ce2f57a9a3cb7d12bad4a364fd8316b8428451ea44ea":"ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83",*ffsha=shared?"1e682d91c681b2dac8a9e84f984a938d7d4c5e85222c0f0a7b88e23766ed7eea":"38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487";
 uint8_t *h=checked_hns_art(argv[1],hsha,shared),*f=checked(argv[3],fsize,argv[5]);free(checked(argv[2],131072,hfsha));free(checked(argv[4],131072,ffsha));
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
 if(shared){
  /* Native menu: Pokémon is the first entry; down one selects Bag. */
  run(dest,8,8);run(dest,0,50);run(dest,128,1);run(dest,0,12);run(dest,1,8);run(dest,0,100);expect_scene(fl,0,0,240,160,"1e5b867972e71b4b6f9c40812142bfa4d0bbf0e53d05b935e01bc5c75ae9c08a");ppm(argv[12],fl);
  run(dest,1,1);run(dest,0,60);run(dest,1,1);run(dest,0,100);run(dest,1,1);run(dest,0,180);run(dest,1,1);run(dest,0,100);expect_scene(fl,0,0,240,160,"a83c95c6504e442a322043286d2043bb3bcce4079b41cb39929e83ca37816762");ppm(argv[13],fl);
  run(dest,1,1);run(dest,0,180);run(dest,1,1);run(dest,0,100);
  for(int i=0;i<3;i++){run(dest,2,1);run(dest,0,100);}
  run(dest,8,8);run(dest,0,50);
  run(dest,128,1);run(dest,0,12);run(dest,128,1);run(dest,0,12);run(dest,1,1);run(dest,0,90);
  for(int i=0;i<4;i++){run(dest,1,1);run(dest,0,100);}
  run(dest,1,1);run(dest,0,1600);run(dest,1,1);run(dest,0,100);
  char saved[4096];require(snprintf(saved,sizeof(saved),"%s.saved.ppm",argv[13])<(int)sizeof(saved),"save capture path");ppm(saved,fl);
 }
 /* Reviewed Pallet starting point (6,8). Approach the new object at (10,9). */
 coords(dest,"initial");run(dest,128,17);run(dest,0,30);coords(dest,"down");run(dest,16,47);run(dest,0,30);coords(dest,"right");run(dest,16,16);run(dest,0,30);coords(dest,"right-one");run(dest,64,8);run(dest,0,30);coords(dest,"facing");ppm(argv[8],fl);
 run(dest,1,8);run(dest,0,100);run(dest,1,8);run(dest,0,120);ppm(argv[9],fl);
 for(int i=0;i<3;i++){run(dest,1,8);run(dest,0,120);}
 require(XgbaTardisTake(&d,&q)&&q.target==7&&q.generation==2&&!memcmp(q.source_sha256,fd,32),"authenticated native Home Johto request");require(!XgbaTardisTake(&d,&q),"return take once");XgbaTardisDisarm(&d);((struct GBA*)dest->board)->xgbaDevice=NULL;
 require(source->saveState(source,after)&&!memcmp(paused,after,n),"suspended H&S state changed");dest->deinit(dest);
 if(!shared){run(source,1,8);run(source,0,100);ppm(argv[10],hl);expect_scene(hl,72,30,145,115,"3aa10c3ebb96cfb96d4ab8973707081058cb38c734e87592118e5d957ca74443");}else ppm(argv[10],hl);
 source->deinit(source);
 free(checked(argv[2],131072,hfsha));if(!shared)free(checked(argv[4],131072,ffsha));free(h);free(f);free(hl);free(fl);free(paused);free(after);
 if(shared)puts("PASS_NATIVE_TARDIS_PARTY_HEAL_RETURN outbound_guest=1 home_guest=1 source_state_unchanged=1 native_potion_use=1 staged_return=1");else puts("PASS_NATIVE_TARDIS_RETURN outbound_guest=1 home_guest=1 source_state_unchanged=1 flash_unchanged=1 party_migration=0 shared_mutation=0");return 0;
}
