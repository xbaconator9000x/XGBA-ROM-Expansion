/* Independent native cold boot for each authored plaintext/CFRU fixture.
 * Underlying source remains unchanged. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=11)return 2;
 unsigned world=atoi(argv[1]);need(world==4||world==5||world==6,"exact plaintext fixture world");
 mLogSetDefaultLogger(&logger);
 for(unsigned i=3;i<11;i+=2){
  struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");api_session=s;
  struct World*w=s->world+world;w->rom=input(argv[2],32u<<20);
  pin(w->rom,32u<<20,world==4?VIS_UB_ROM:world==5?VIS_OD_ROM:"05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232");
  w->flash=input(argv[i],FLASH);w->flash_size=FLASH;
  XgbaProviderSha256(w->rom,32u<<20,w->digest);w->gated=world==4;mount(w,world);
  if(world!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
  if(world==4)need(seamless_unbound(w),"native Unbound title/Continue");
  else if(world==5)need(seamless_odyssey(w),"native Odyssey title/Continue");
  else{
   static const unsigned k[]={0,8,0,1,0,1,0,1,0,1,0},f[]={900,15,60,8,140,12,75,10,155,10,395};
   for(unsigned j=0;j<11;j++)hidden_frames(w,k[j],f[j]);
   struct mCore*c=w->core;
   need(c->busRead32(c,UB_CB1)==UB_FIELD_CB1&&c->busRead32(c,UB_CB2)==UB_FIELD_CB2,
        "native Radical Red stable field callbacks");
  }
  need(w->core->busRead8(w->core,0x02024029)==6,"all native fixture party slots");
  void*actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);
  need(actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH),"native exact cold Flash");free(actual);
  dump(w,argv[i+1]);printf("PASS native plaintext cold fixture %u %u\n",world,i/2);
  xgba_visual_close((struct XgbaVisual*)s);
 }
 return 0;
}
