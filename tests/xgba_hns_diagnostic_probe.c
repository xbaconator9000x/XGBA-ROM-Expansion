/* R129 developer-only native H&S read-only diagnostics.
 * A prepared portal request is observed and frozen; no destination is mounted.
 * No guest memory writes or native gameplay fabrication.
 */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static void snapshot(struct World*w,const char*file){
 uint8_t*p=malloc(XGBA_PC_SNAPSHOT_BYTES);need(p&&pc_copy_snapshot(w,p,XGBA_PC_SNAPSHOT_BYTES),"native snapshot");
 need(private_bytes(file,p,XGBA_PC_SNAPSHOT_BYTES),"snapshot save");free(p);
}
static void hs_shot(struct World*w,const char*file){
 FILE*f=fopen(file,"wbx");need(f!=NULL,"LCD path");fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){uint8_t v[3];rgb(w->lcd[i],v);need(fwrite(v,1,3,f)==3,"LCD read");}need(!fclose(f),"LCD close");
}
int main(int argc,char**argv){
 if(argc!=4)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);w.flash=input(argv[2],FLASH);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);char h[65];hex(w.digest,h);
 bool portal=!strcmp(h,"b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213");
 need(portal||!strcmp(h,"69f46c26617903f8877a400289134e4a41aafe7c0829c8174f917c065af7ca71"),"exact R129 H&S diagnostic ROM required");
 uint8_t hash[32];XgbaProviderSha256(w.flash,FLASH,hash);hex(hash,h);need(!strcmp(h,argv[3]),"exact diagnostic native Flash required");
 mount(&w,7);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 char op[16],arg[4096];unsigned n;bool stopped=false;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"p")){struct mCore*c=w.core;unsigned b=c->busRead32(c,0x030041d8u);
   printf("SB1=%08x ",b);if(b>=0x02000000&&b<0x0203f000)printf("POS=%u,%u,%u,%u count=%u ",c->busRead16(c,b+4),c->busRead16(c,b+6),c->busRead8(c,b+8),c->busRead8(c,b+9),c->busRead8(c,b+0x238));
   printf("boarded=%u\n",w.device.tardis_inside);continue;}
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");snapshot(&w,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot path");hs_shot(&w,arg);continue;}
  if(!strcmp(op,"arm")){need(portal&&!stopped&&XgbaTardisArm(&w.device,w.digest,1u<<3,1),"diagnostic route arm");w.device.tardis_walk_enabled=1;puts("host diagnostic Ghost Grey route armed; no destination mounted");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(portal&&!stopped&&XgbaTardisTake(&w.device,&req),"native route request absent");
   need(req.target==3&&req.generation==1&&!memcmp(req.source_sha256,w.digest,32)&&w.device.tardis_inside,"wrong native route custody");
   need(!XgbaTardisTake(&w.device,&req),"duplicate native request");stopped=true;
   puts("PASS native H&S boarded request route=3 generation=1 source hash exact; frozen, no destination mounted");continue;}
  need(!stopped,"native caller must remain frozen after request");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"native key");
  if(!strcmp(op,"step"))hidden_frames(&w,key,n);
  else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(&w,key,1);hidden_frames(&w,0,24);}
  else fail("unknown native operation");
 }
 w.core->deinit(w.core);free(w.lcd);free(w.flash);free(w.rom);return 0;
}
