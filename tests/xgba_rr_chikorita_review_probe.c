#ifndef XGBA_RR_REVIEW_ROM
#define XGBA_RR_REVIEW_ROM "05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a"
#endif
#ifndef XGBA_RR_REVIEW_FLASH
#define XGBA_RR_REVIEW_FLASH "2be1801db5f4626ddcfbcf8df19dea45a3a2aac03f4a612041e57f2e012994de"
#endif
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static void ggshot(struct World*w,const char*name){
 FILE*f=fopen(name,"wbx");need(f!=NULL,"LCD path");fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){uint8_t v[3];rgb(w->lcd[i],v);need(fwrite(v,1,3,f)==3,"LCD read");}need(!fclose(f),"LCD close");
}
int main(int argc,char**argv){
 if(argc!=3)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);XgbaProviderSha256(w.rom,32u<<20,w.digest);char h[65];hex(w.digest,h);
 need(!strcmp(h,XGBA_RR_REVIEW_ROM),"exact RR selector required");
 w.flash=input(argv[2],FLASH);uint8_t sha[32];XgbaProviderSha256(w.flash,FLASH,sha);hex(sha,h);need(!strcmp(h,XGBA_RR_REVIEW_FLASH),"exact unowned R139 diagnostic Flash required");w.flash_size=FLASH;
 mount(&w,6);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 char op[16],arg[4096];unsigned n;
 while(scanf("%15s",op)==1){
 if(!strcmp(op,"quit"))break;
 if(!strcmp(op,"p")){struct mCore*c=w.core;unsigned p=c->busRead32(c,0x03005008u);if(p>=0x02000000u&&p<0x0203f000u)printf("POS=%u,%u group=%u map=%u count=%u\n",c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5),c->busRead8(c,0x02024029u));continue;}
 if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot");ggshot(&w,arg);continue;}
 if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snap");uint8_t*data=malloc(XGBA_PC_SNAPSHOT_BYTES);need(data&&pc_copy_snapshot(&w,data,XGBA_PC_SNAPSHOT_BYTES)&&private_bytes(arg,data,XGBA_PC_SNAPSHOT_BYTES),"snapshot");free(data);continue;}
 if(!strcmp(op,"flash")){need(scanf("%4095s",arg)==1,"Flash");size_t size=0;const uint8_t*raw=w.core->getMemoryBlock(w.core,15,&size);need(raw&&size==FLASH&&private_bytes(arg,raw,FLASH),"Flash save");continue;}
 need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"native key");
 if(!strcmp(op,"step"))hidden_frames(&w,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(&w,key,1);hidden_frames(&w,0,24);}else fail("unknown op");
 }
 w.core->deinit(w.core);free(w.lcd);free(w.flash);free(w.rom);return 0;
}
