/* Independent post-R188 native cold Continue, exact diagnostic saved bank. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=4)return 2;
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"independent native host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 struct World*e=s->world+2;e->rom=input(argv[1],profiles[2].size);e->flash=input(argv[2],FLASH);e->flash_size=FLASH;
 pin(e->rom,profiles[2].size,VIS_EE_ROM);pin(e->flash,FLASH,"9bad7f92f391b3f6d6704ec551830580a8293f862d7e4441015193b7fe9545c6");
 XgbaProviderSha256(e->rom,profiles[2].size,e->digest);mount(e,2);e->core->rtc.override=RTC_FIXED;e->core->rtc.value=1797991200000LL;
 need(seamless_ee(e),"independent native EE cold Continue after ordinary Save");
 dump(e,argv[3]);puts("PASS exact independently cold-loaded EE native save after actual paired route");
 xgba_visual_close((struct XgbaVisual*)s);return 0;
}
