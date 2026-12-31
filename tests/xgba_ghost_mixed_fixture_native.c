/* Exact four Ghost Grey diagnostic saves. Native Continue, no memory writes. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=10)return 2;
 mLogSetDefaultLogger(&logger);
 for(unsigned i=2;i<10;i+=2){
  struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"native session");api_session=s;
  struct World*w=s->world+3;w->rom=input(argv[1],32u<<20);
  pin(w->rom,32u<<20,"0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677");
  w->flash=input(argv[i],FLASH);w->flash_size=FLASH;
  XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,3);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  static const unsigned k[]={0,8,0,1,0,1,0,1,0,2,0},f[]={300,1,30,1,180,8,600,12,600,6,100};
  for(unsigned j=0;j<11;j++)hidden_frames(w,k[j],f[j]);
  struct mCore*c=w->core;
  need(c->busRead32(c,UB_CB1)==UB_FIELD_CB1&&c->busRead32(c,UB_CB2)==UB_FIELD_CB2,
       "native Ghost Grey stable field");
  need(c->busRead8(c,0x02024029)==6,"actual six Ghost Grey party slots");
  void*actual=NULL;size_t n=c->savedataClone(c,&actual);
  need(actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH),"native complete Ghost Grey cold Flash");free(actual);
  dump(w,argv[i+1]);printf("PASS native Ghost Grey cold fixture %u\n",i/2);
  xgba_visual_close((struct XgbaVisual*)s);
 }
 return 0;
}
