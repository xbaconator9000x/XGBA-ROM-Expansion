/* Exact private Ghost Grey input diagnostic; never write source ROM. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
#define GHOST_ROM "1e00ca8b1c10702dd82f0e5abb855677bbcb175e69c54a795e243485c4a77c85"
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
 if(argc!=3)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],16u<<20);hashcheck(w.rom,16u<<20,GHOST_ROM);
 if(argc==3){
  w.flash=input(argv[2],FLASH);
  uint8_t digest[32];char h[65];XgbaProviderSha256(w.flash,FLASH,digest);hex(digest,h);need(!strcmp(h,"15a40c97a8743552fe85f29eb5130bd3809bd0133df4c2702a87450f3a72de94")||!strcmp(h,"1fcff18bf1326c2dd50b8ffe195e124ce21105240e70bbc64e3ed1ff960a1447"),"exact private diagnostic seed mismatch");
 }else{w.flash=malloc(FLASH);need(w.flash!=NULL,"blank Flash");memset(w.flash,255,FLASH);}
 w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,16u<<20,w.digest);mount(&w,1);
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
  if(!strcmp(op,"party")){
   need(argc==3,"party witness requires exact saved seed");
   struct mCore*c=w.core;const uint32_t p=c->busRead32(c,0x03005008u);
   need(p>=0x02000000u&&p<=0x02040000u-0x3d01u,"invalid Ghost SaveBlock1 pointer");
   need(c->busRead32(c,0x030030f0u)==0x08056535u&&c->busRead32(c,0x030030f4u)==0x080565b5u&&c->busRead32(c,0x02036dfcu)==0x082d5668u&&c->busRead16(c,p)==8&&c->busRead16(c,p+2)==5&&c->busRead8(c,p+4)==4&&c->busRead8(c,p+5)==3,"not resident at natural Ghost lab");
   uint8_t*raw=flash_now(&w);const uint8_t*a=native_section(raw,1,0x08012025u);
   need(a&&rd32(a+0xffc)==2&&rd32(a+0x34)==1&&c->busRead8(c,0x02024029u)==1&&!memcmp(raw,w.flash,FLASH),"Ghost native party/save mismatch");
   uint8_t digest[32];char h[65];XgbaProviderSha256(a+0x38,100,digest);hex(digest,h);
   need(!strcmp(h,"1b1cbb3bbe3162128caedbee104c2ba1119df3830164f9dfe1cdc8c7f2851050"),"not native Rowlet party record");
   unsigned aliases=0;for(uint32_t addr=0x02000000u;addr<=0x02040000u-100;addr+=4){if(c->busRead32(c,addr)!=rd32(a+0x38))continue;unsigned i=0;for(;i<100;i++)if(c->busRead8(c,addr+i)!=a[0x38+i])break;if(i==100){printf("Ghost exact party RAM alias %08x\n",addr);aliases++;}}
   need(aliases==2,"unexpected Ghost party RAM aliases");
   for(unsigned i=0;i<100;i++)need(c->busRead8(c,0x02024284u+i)==a[0x38+i]&&c->busRead8(c,p+0x38+i)==a[0x38+i],"live party and SaveBlock1 aliases not verified");
   printf("PASS GHOST ROWLET LIVE PARTY native PID=%u OT=%u HP=%u/%u aliases=%u\n",rd32(a+0x38),rd32(a+0x3c),rd16(a+0x38+86),rd16(a+0x38+88),aliases);free(raw);continue;
  }
  if(!strcmp(op,"unchanged")){
   uint8_t *raw=flash_now(&w);need(!memcmp(raw,w.flash,FLASH),"Diagnostic Flash changed");free(raw);puts("PASS DIAGNOSTIC FLASH UNCHANGED");continue;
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
