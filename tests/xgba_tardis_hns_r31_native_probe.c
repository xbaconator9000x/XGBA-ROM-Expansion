/* Diagnostic only: one guest, native movement/Save/request, no host route or ROM/RAM writes. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main

int main(int argc,char **argv){
 if(argc!=4)return 2;
 mLogSetDefaultLogger(&logger);
 struct World w={0};
 w.rom=input(argv[1],32u<<20);w.flash=strcmp(argv[2],"-")?input(argv[2],FLASH):malloc(FLASH);w.flash_size=FLASH;
 need(w.flash!=NULL,"no blank volatile Flash");if(!strcmp(argv[2],"-"))memset(w.flash,255,FLASH);
 XgbaProviderSha256(w.rom,32u<<20,w.digest);char hx[65];hex(w.digest,hx);
 need(!strcmp(hx,"4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0"),"wrong exact reviewed H&S walk build");
 mount(&w,7);
 need(XgbaTardisArm(&w.device,w.digest,1u<<1,1),"cannot arm Johto destination");
 FILE *script=fopen(argv[3],"r");need(script!=NULL,"cannot open replay input");
 struct mCore *c=w.core;struct XgbaTardisRequest q={0};const uint8_t *initial=native_section(w.flash,0,0x08012025u);unsigned requests=0, last_gen=initial?rd32(initial+0xffc):0, save_count=0;char op;unsigned n;
 while(fscanf(script," %c %u",&op,&n)==2){
  if(op=='c'){
   unsigned a=c->busRead32(c,0x030041d8u);void *live=NULL;
   need(a>=0x02000000&&a<0x02040000&&c->busRead16(c,a+4)==23&&c->busRead16(c,a+6)==12
      &&!c->busRead16(c,a+8)&&c->busRead16(c,a+0x1abc+2*0xf7)==1
      &&c->busRead16(c,a+0x1abc+2*0x75)==2,"not expected native New Bark position/D flags");
   need(c->savedataClone(c,&live)==FLASH&&live&&!memcmp(live,w.flash,FLASH),"cold continued Flash differs");
   unsigned nonuniform=0;for(unsigned j=1;j<W*H;j++)if(w.lcd[j]!=w.lcd[0])++nonuniform;
   need(nonuniform>100,"cold Continue did not render native field");
   printf("PASS cold native field New Bark (23,12), D flags 1/2, exact Flash, %u nonuniform LCD pixels\n",nonuniform);
   free(live);continue;
  }
  if(op=='p'){
   unsigned a=c->busRead32(c,0x030041d8u);
   if(a>=0x02000000&&a<0x02040000)
    printf("FIELD mark=%u map=%u,%u pos=%d,%d vars=%u/%u\n",n,c->busRead8(c,a+8),c->busRead8(c,a+9),(int16_t)c->busRead16(c,a+4),(int16_t)c->busRead16(c,a+6),c->busRead16(c,a+0x1abc+2*0xf7),c->busRead16(c,a+0x1abc+2*0x75));
   continue;
  }
  if(op=='s'){
   void *live=NULL;need(c->savedataClone(c,&live)==FLASH&&live,"cannot read Flash");
   const uint8_t *b=native_section(live,0,0x08012025u);need(b&&rd32(b+0xffc)>last_gen,"ordinary Save did not advance");
   last_gen=rd32(b+0xffc);++save_count;uint8_t d[32];XgbaProviderSha256(live,FLASH,d);hex(d,hx);
   printf("PASS native Save generation=%u SHA-256=%s\n",last_gen,hx);
   const char *out=getenv("XGBA_R31_PRIVATE_FLASH");
   if(out&&*out){
    FILE *f=fopen(out,"wbx");need(f!=NULL,"cannot open private output Flash");
    need(fwrite(live,1,FLASH,f)==FLASH&&!fclose(f),"private Flash write failed");
   }
   free(live);continue;
  }
  if(op=='v'){
   const char *path=getenv("XGBA_R31_PRIVATE_LCD");need(path&&*path,"private LCD destination missing");
   FILE *f=fopen(path,"wb");need(f!=NULL,"cannot open private LCD");fprintf(f,"P6\n%d %d\n255\n",W,H);
   for(unsigned i=0;i<W*H;i++){unsigned char rgb8[3];rgb(w.lcd[i],rgb8);need(fwrite(rgb8,1,3,f)==3,"private LCD write error");}
   need(!fclose(f),"private LCD close error");continue;
  }
  unsigned key=op=='i'?0:op=='a'?1:op=='b'?2:op=='t'?8:op=='r'?16:op=='l'?32:op=='u'?64:op=='d'?128:512;
  need(key<512&&n&&n<=2500,"invalid key/frame count");
  hidden_frames(&w,key,n);
  if(XgbaTardisTake(&w.device,&q)){
   need(++requests==1&&q.target==1&&q.generation==1&&!memcmp(q.source_sha256,w.digest,32),"wrong or duplicate native guest request");
   puts("PASS native guest request H&S -> FireRed authenticated on exact walk ROM");
  }
 }
 need(feof(script)&&!ferror(script)&&!fclose(script),"invalid replay file");
 if(!getenv("XGBA_R31_INSPECT"))need(requests==1&&save_count>0,"native Save or guest request not witnessed");
 return 0;
}
