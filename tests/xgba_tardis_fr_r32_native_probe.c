/* Diagnostic only: one guest, native movement/Save/request, no host route or ROM/RAM writes. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
#include "xgba_tardis_fr_r32_abi.h"

int main(int argc,char **argv){
 if(argc!=4)return 2;
 mLogSetDefaultLogger(&logger);
 struct World w={0};
 w.rom=input(argv[1],16u<<20);w.flash=strcmp(argv[2],"-")?input(argv[2],FLASH):malloc(FLASH);w.flash_size=FLASH;
 need(w.flash!=NULL,"no blank volatile Flash");if(!strcmp(argv[2],"-"))memset(w.flash,255,FLASH);
 XgbaProviderSha256(w.rom,16u<<20,w.digest);char hx[65];hex(w.digest,hx);
 need(!strcmp(hx,"e22554fa6c4b3bf968564f4cc0ef3dcfc07653e48c003865b3b779a1ebdb889d"),"wrong experimental FireRed candidate");
 mount(&w,1);
 need(XgbaTardisArm(&w.device,w.digest,1u<<7,1),"cannot arm Johto destination");
 FILE *script=fopen(argv[3],"r");need(script!=NULL,"cannot open replay input");
 struct mCore *c=w.core;struct XgbaTardisRequest q={0};unsigned requests=0, last_gen=0, cold=0;char op;unsigned n;
 while(fscanf(script," %c %u",&op,&n)==2){
  if(op=='p'){
   unsigned a=XGBA_R32_gObjectEvents+c->busRead8(c,XGBA_R32_gPlayerAvatar+5)*36;
   printf("FIELD mark=%u callback=%08x/%08x map=%u,%u pos=%d,%d\n",n,c->busRead32(c,XGBA_R32_gMain),c->busRead32(c,XGBA_R32_gMain+4),c->busRead8(c,a+10),c->busRead8(c,a+9),(int)c->busRead16(c,a+16)-7,(int)c->busRead16(c,a+18)-7);
   continue;
  }
  if(op=='s'){
   void *live=NULL;need(c->savedataClone(c,&live)==FLASH&&live,"cannot read Flash");
   const uint8_t *b=native_section(live,0,0x08012025u);need(b&&rd32(b+0xffc)>last_gen,"ordinary Save did not advance");
   last_gen=rd32(b+0xffc);uint8_t d[32];XgbaProviderSha256(live,FLASH,d);hex(d,hx);
   printf("PASS native Save generation=%u SHA-256=%s\n",last_gen,hx);
   if(n==1){const char *path=getenv("XGBA_R32_PRIVATE_FLASH");need(path!=NULL,"private Flash output missing");
   FILE *f=fopen(path,"wbx");need(f&&fwrite(live,1,FLASH,f)==FLASH&&!fclose(f),"Flash export failed");}
   free(live);continue;
  }
  if(op=='c'){
   void *live=NULL;need(c->savedataClone(c,&live)==FLASH&&live&&!memcmp(live,w.flash,FLASH),"cold Flash differs");
   const uint8_t *sb1=native_section(live,1,0x08012025u), *sb2=native_section(live,0,0x08012025u);
   need(sb1&&sb2,"missing native saveblock sectors");
   unsigned slot=c->busRead8(c,XGBA_R32_gPlayerAvatar+5);need(slot<16,"bad live object slot");
   unsigned obj=XGBA_R32_gObjectEvents+slot*36;
   need(c->busRead32(c,XGBA_R32_gMain)==XGBA_R32_CB1_Overworld&&c->busRead32(c,XGBA_R32_gMain+4)==XGBA_R32_CB2_Overworld,"native field callbacks not ready");
   need(c->busRead8(c,obj+8)==255&&c->busRead8(c,obj+9)==0&&c->busRead8(c,obj+10)==3&&c->busRead16(c,obj+16)==27&&c->busRead16(c,obj+18)==21,"not native Pallet box position");
   need(rd16(sb1)==20&&rd16(sb1+2)==14&&sb1[4]==3&&sb1[5]==0,"saved position differs");
   unsigned b1=c->busRead32(c,XGBA_R32_gSaveBlock1Ptr), b2=c->busRead32(c,XGBA_R32_gSaveBlock2Ptr);
   need(b1>=0x02000000&&b1+0x3d68<=0x02040000&&b2>=0x02000000&&b2+0xf24<=0x02040000,"live saveblocks invalid");
   for(unsigned j=0;j<14;j++)if(j!=9)need(c->busRead8(c,b2+j)==sb2[j],"trainer identity mirror differs");
   need(c->busRead8(c,XGBA_R32_gPlayerPartyCount)==sb1[0x34]&&c->busRead8(c,b1+0x34)==sb1[0x34],"party count mismatch");
   for(unsigned j=0;j<600;j++)need(c->busRead8(c,XGBA_R32_gPlayerParty+j)==sb1[0x38+j]&&c->busRead8(c,b1+0x38+j)==sb1[0x38+j],"party mirror mismatch");
   uint32_t savedkey=rd32(sb2+0xf20), livekey=c->busRead32(c,b2+0xf20);
   need((c->busRead32(c,b1+0x290)^livekey)==(rd32(sb1+0x290)^savedkey),"decoded money differs");
   need((c->busRead16(c,b1+0x294)^(uint16_t)livekey)==(rd16(sb1+0x294)^(uint16_t)savedkey),"decoded coins differ");
   for(unsigned j=0x296;j<0x310;j++)need(c->busRead8(c,b1+j)==sb1[j],"registered item or PC item mirror mismatch");
   for(unsigned j=0x310;j<0x5f8;j+=4){
    need(c->busRead16(c,b1+j)==rd16(sb1+j),"bag item ID differs");
    need((c->busRead16(c,b1+j+2)^(uint16_t)livekey)==(rd16(sb1+j+2)^(uint16_t)savedkey),"decoded bag quantity differs");
   }
   printf("PASS native encryption key validated semantically; cold key %s\n",savedkey==livekey?"retained":"rotated");
   unsigned pixels=0;for(unsigned j=1;j<W*H;j++)if(w.lcd[j]!=w.lcd[0])++pixels;
   need(pixels>100,"invalid field LCD");free(live);++cold;
   printf("PASS cold Pallet (20,14) exact Flash and RAM trainer, party, money, bag and key mirrors; LCD pixels=%u\n",pixels);continue;
  }
  if(op=='v'){
   const char *path=getenv("XGBA_R32_PRIVATE_LCD");need(path&&*path,"private LCD destination missing");
   FILE *f=fopen(path,"wb");need(f!=NULL,"cannot open private LCD");fprintf(f,"P6\n%d %d\n255\n",W,H);
   for(unsigned i=0;i<W*H;i++){unsigned char rgb8[3];rgb(w.lcd[i],rgb8);need(fwrite(rgb8,1,3,f)==3,"private LCD write error");}
   need(!fclose(f),"private LCD close error");continue;
  }
  unsigned key=op=='i'?0:op=='a'?1:op=='b'?2:op=='t'?8:op=='r'?16:op=='l'?32:op=='u'?64:op=='d'?128:512;
  need(key<512&&n&&n<=2500,"invalid key/frame count");
  hidden_frames(&w,key,n);
  if(XgbaTardisTake(&w.device,&q)){
   need(++requests==1&&q.target==7&&q.generation==1&&!memcmp(q.source_sha256,w.digest,32),"wrong or duplicate native guest request");
   puts("PASS native guest request FireRed -> Johto authenticated on experimental candidate");
  }
 }
 need(feof(script)&&!ferror(script)&&!fclose(script),"invalid replay file");
 if(getenv("XGBA_R32_COLD"))need(cold==1&&!requests,"cold witness missing or unexpected request");else if(!getenv("XGBA_R32_INSPECT"))need(requests==1&&last_gen>1,"second native Save or guest request not witnessed");
 return 0;
}
