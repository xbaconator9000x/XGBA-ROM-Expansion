/* Fresh native Shadow Base Continue after the ordinary mixed-route Save. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=4)return 2;
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"independent native host");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+4;w->rom=input(argv[1],32u<<20);w->flash=input(argv[2],FLASH);w->flash_size=FLASH;w->gated=true;
 pin(w->rom,32u<<20,VIS_UB_ROM);pin(w->flash,FLASH,"65d62365d4f8a1e72cb752a77fbec7b1483ffc341294e23ce2cc3351a18a492b");
 XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,4);
 need(seamless_unbound(w)&&w->core->busRead8(w->core,0x02024029)==6,"independent six-party native Shadow Base Continue");
 dump(w,argv[3]);puts("PASS independently cold-loaded exact six-party mixed-route native Save");
 xgba_visual_close((struct XgbaVisual*)s);return 0;
}
