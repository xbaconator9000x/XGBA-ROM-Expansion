/* Exact native independent cold RR proof; no other world mounted. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
int main(int argc,char**argv){
 if(argc!=5)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);w.flash=input(argv[2],FLASH);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);char h[65];hex(w.digest,h);
 need(!strcmp(h,"05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a"),"exact RR selector required");
 uint8_t d[32];XgbaProviderSha256(w.flash,FLASH,d);hex(d,h);need(!strcmp(h,argv[3]),"exact private ordinary RR Flash required");
 mount(&w,6);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 static const unsigned keys[]={0,8,0,1,0,1,0,1,0,1,0},frames[]={900,15,60,8,140,12,75,10,155,10,395};
 for(unsigned j=0;j<sizeof keys/sizeof *keys;j++)hidden_frames(&w,keys[j],frames[j]);
 need(pc_portal_cold_active(&w,1),"native independent RR cold field refused");
 uint8_t*raw=malloc(XGBA_PC_SNAPSHOT_BYTES);need(raw&&pc_copy_snapshot(&w,raw,XGBA_PC_SNAPSHOT_BYTES)&&private_bytes(argv[4],raw,XGBA_PC_SNAPSHOT_BYTES),"native cold snapshot");
 puts("PASS independent native RR Continue, exact Flash/field/aliases");free(raw);w.core->deinit(w.core);free(w.lcd);free(w.rom);free(w.flash);return 0;
}
