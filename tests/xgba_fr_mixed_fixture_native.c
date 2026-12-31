/* Four independent title / Continue cycles into actual native FR field.
 * Exact diagnostics only, no raw original file mutation or owner publication. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=10)return 2;
 mLogSetDefaultLogger(&logger);
 for(unsigned i=2;i<10;i+=2){
  struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"native session");api_session=s;
  struct World*w=s->world+1;w->rom=input(argv[1],profiles[1].size);
  pin(w->rom,profiles[1].size,VIS_FR_ROM);
  w->flash=input(argv[i],FLASH);w->flash_size=FLASH;
  XgbaProviderSha256(w->rom,profiles[1].size,w->digest);mount(w,1);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  need(seamless_firered(w),"fixture native title/Continue failed");dump(w,argv[i+1]);
  printf("PASS fresh native FireRed cold %u\n",i/2);
  xgba_visual_close((struct XgbaVisual*)s);
 }
 return 0;
}
