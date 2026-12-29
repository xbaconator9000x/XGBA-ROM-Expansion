/* R144 isolated read-only-input H&S runtime view. No transfer publication. */
#ifndef XGBA_HNS_SPIRITLE_FLASH
#define XGBA_HNS_SPIRITLE_FLASH "109bbfcb46b8cd43ea85addea9e94a8b6d7f4d70a3fbb7a272d9d7c8d189f681"
#endif
#ifndef XGBA_HNS_SPIRITLE_MOUNT
#define XGBA_HNS_SPIRITLE_MOUNT "e98aabc0546a76970a7c175240ef917349610c3cfa7b072e70c70705d684184b"
#endif
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static void hs_shot(struct World*w,const char*name){
 FILE*f=fopen(name,"wbx");need(f!=NULL,"LCD path");fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){uint8_t v[3];rgb(w->lcd[i],v);need(fwrite(v,1,3,f)==3,"LCD read");}need(!fclose(f),"LCD close");
}
int main(int argc,char**argv){
 if(argc!=3)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);XgbaProviderSha256(w.rom,32u<<20,w.digest);char h[65];hex(w.digest,h);
 need(!strcmp(h,XGBA_HNS_SPIRITLE_MOUNT),"exact R144 H&S runtime overlay required");
 w.flash=input(argv[2],FLASH);uint8_t sha[32];XgbaProviderSha256(w.flash,FLASH,sha);hex(sha,h);
 need(!strcmp(h,XGBA_HNS_SPIRITLE_FLASH),"exact reviewed Spiritle H&S Flash required");w.flash_size=FLASH;
 mount(&w,7);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 char op[16],arg[4096];unsigned n;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"p")){struct mCore*c=w.core;unsigned b=c->busRead32(c,0x030041d8u);if(b>=0x02000000&&b<0x0203f000)printf("POS=%u,%u,%u,%u count=%u\n",c->busRead16(c,b+4),c->busRead16(c,b+6),c->busRead8(c,b+8),c->busRead8(c,b+9),c->busRead8(c,b+0x238));continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot");hs_shot(&w,arg);continue;}
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snap");uint8_t*data=malloc(XGBA_PC_SNAPSHOT_BYTES);need(data&&pc_copy_snapshot(&w,data,XGBA_PC_SNAPSHOT_BYTES)&&private_bytes(arg,data,XGBA_PC_SNAPSHOT_BYTES),"snapshot");free(data);continue;}
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"native key");
  if(!strcmp(op,"step"))hidden_frames(&w,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(&w,key,1);hidden_frames(&w,0,24);}else fail("unknown operation");
 }
 w.core->deinit(w.core);free(w.lcd);free(w.flash);free(w.rom);return 0;
}
