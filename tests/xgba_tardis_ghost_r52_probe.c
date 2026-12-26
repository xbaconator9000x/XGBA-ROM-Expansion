/* Exact private Ghost Grey input diagnostic; never write source ROM. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
#define GHOST_ROM "9d1fc1b401d60913913daa031a6c05fbcf96067492073d3bd7414a39975f08f2"
static void gg_lcd(struct World*w,const char*path){
 FILE*f=fopen(path,"wbx");need(f!=NULL,"private LCD path exists");
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char p[3];rgb(w->lcd[i],p);need(fwrite(p,1,3,f)==3,"LCD write");}
 need(!fclose(f),"LCD close");
}
static void gg_position(struct World*w){
 struct mCore*c=w->core;uint32_t p=c->busRead32(c,0x03005008u);
 printf("CB1=%08x CB2=%08x MAPLAYOUT=%08x SB1=%08x",c->busRead32(c,0x030030f0u),c->busRead32(c,0x030030f4u),c->busRead32(c,0x02036dfcu),p);
 if(p>=0x02000000u&&p<0x0203f000u)printf(" POS=%u,%u group=%u map=%u PLAYERPARTY=%u",c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5),c->busRead8(c,0x02024029u));
 puts("");fflush(stdout);
}
int main(int argc,char**argv){
 if(argc!=2&&argc!=3)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);hashcheck(w.rom,32u<<20,GHOST_ROM);
 if(argc==3){
  w.flash=input(argv[2],FLASH);
  hashcheck(w.flash,FLASH,"0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f");
 }else{w.flash=malloc(FLASH);need(w.flash!=NULL,"blank Flash");memset(w.flash,255,FLASH);}
 w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);mount(&w,3);
 w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 char op[16],arg[4096];unsigned n;bool armed=false;unsigned target=0;struct XgbaTardisRequest req={0};
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"resident")){
   need(argc==3,"resident probe requires the exact seed");
   struct mCore*c=w.core;
   const uint32_t p=c->busRead32(c,0x03005008u);
   need(p>=0x02000000u&&p<=0x0203fffau,"invalid live map pointer");
   need(c->busRead32(c,0x030030f0u)==0x08056535u&&c->busRead32(c,0x030030f4u)==0x080565b5u&&c->busRead32(c,0x02036dfcu)==0x082dd4c0u&&c->busRead16(c,p)==25&&c->busRead16(c,p+2)==14&&c->busRead8(c,p+4)==3&&c->busRead8(c,p+5)==0,"not resident at Pallet phonebox");
   uint8_t *raw=flash_now(&w);
   need(!memcmp(raw,w.flash,FLASH),"Continue changed original Flash");free(raw);
   puts("PASS RESIDENT PALLET WITH UNCHANGED FLASH");continue;
  }
  if(!strcmp(op,"p")){gg_position(&w);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot file");gg_lcd(&w,arg);puts("SHOT");continue;}
  if(!strcmp(op,"flash")){need(scanf("%4095s",arg)==1,"save file");uint8_t*raw=flash_now(&w);need(private_bytes(arg,raw,FLASH),"Flash capture");showhash("FLASH",raw);const uint8_t*s=native_section(raw,1,0x08012025u);if(s)printf("NATIVE SAVE gen=%u pos=%u,%u group=%u map=%u party=%u\n",rd32(s+0xffc),rd16(s),rd16(s+2),s[4],s[5],rd32(s+0x34));free(raw);continue;}
  if(!strcmp(op,"arm")){need(scanf("%u",&target)==1&&target>=1&&target<=7&&target!=3,"route");need(XgbaTardisArm(&w.device,w.digest,1u<<target,1),"arm provider");armed=true;puts("ARMED");continue;}
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");uint32_t key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step")){hidden_frames(&w,key,n);}
  else if(!strcmp(op,"tap")){for(unsigned i=0;i<n;i++){hidden_frames(&w,key,1);hidden_frames(&w,0,24);}}
  else fail("unknown command");
  if(XgbaTardisTake(&w.device,&req)){need(armed&&req.target==target&&req.generation==1&&!memcmp(req.source_sha256,w.digest,32),"invalid request");need(!XgbaTardisTake(&w.device,&req),"duplicate request");puts("PASS AUTHENTICATED NATIVE REQUEST");armed=false;}
  gg_position(&w);
 }
 w.core->deinit(w.core);free(w.rom);free(w.flash);free(w.lcd);return 0;
}
