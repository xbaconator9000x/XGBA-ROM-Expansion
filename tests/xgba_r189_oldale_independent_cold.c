/* Independent post-R188 native cold Continue, exact diagnostic saved bank. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=4)return 2;
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"independent native host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 struct World*e=s->world+2;e->rom=input(argv[1],profiles[2].size);e->flash=input(argv[2],FLASH);e->flash_size=FLASH;
 pin(e->rom,profiles[2].size,VIS_EE_ROM);pin(e->flash,FLASH,"5bda95900372c438c3d2f5a2de02a03a7c79801fbbe445927b5f5f07166dc95f");
 XgbaProviderSha256(e->rom,profiles[2].size,e->digest);mount(e,2);e->core->rtc.override=RTC_FIXED;e->core->rtc.value=1797991200000LL;
 struct mCore*c=e->core;hidden_frames(e,0,1000);
 need(c->busRead32(c,EE_MAIN+4)==0x0815f711u,"cold title");
 hidden_frames(e,8,8);hidden_frames(e,0,80);
 need(c->busRead32(c,EE_MAIN+4)==0x08211b61u,"cold intro menu");
 hidden_frames(e,8,8);hidden_frames(e,0,80);
 hidden_frames(e,1,8);hidden_frames(e,0,120);
 need(c->busRead32(c,EE_MAIN+4)==0x0817a3a9u,"native cold Continue selection");
 hidden_frames(e,1,1);hidden_frames(e,0,270);
 need(c->busRead32(c,EE_MAIN)==0x08191119u&&c->busRead32(c,EE_MAIN+4)==0x08193c89u,"native Oldale field callbacks");
 uint32_t sb=c->busRead32(c,EE_SB1_PTR);
 need(c->busRead16(c,sb)==10&&c->busRead16(c,sb+2)==2&&c->busRead8(c,sb+4)==2&&c->busRead8(c,sb+5)==2,"actual Oldale Center PC position");
 void*actual=0;size_t n=c->savedataClone(c,&actual);
 need(actual&&n==FLASH&&!memcmp(actual,e->flash,FLASH),"complete prior ordinary Flash exact");free(actual);
 dump(e,argv[3]);puts("PASS exact independently cold-loaded EE native save after real native Box 2 slot 20 withdrawal");
 xgba_visual_close((struct XgbaVisual*)s);return 0;
}
