/* Grouped exact native paused-stage/rollback diagnostic; no live owner
 * publication, no route authorization. */
#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
#include "../integration/mgba/xgba_guest_live_guard.h"
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact diagnostic input");}
int main(int argc,char**argv){
 if(argc!=6)return 2;setvbuf(stdout,NULL,_IOLBF,0);unsigned id=atoi(argv[1]);need(id==2,"exact reviewed guest only");
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+id;w->rom=input(argv[2],profiles[id].size);w->flash=input(argv[3],FLASH);w->flash_size=FLASH;
 pin(w->rom,profiles[id].size,visual_identity(id,false));
 pin(w->flash,FLASH,"5bda95900372c438c3d2f5a2de02a03a7c79801fbbe445927b5f5f07166dc95f");
 XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
 if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
 struct mCore*c=w->core;hidden_frames(w,0,1000);
 need(c->busRead32(c,EE_MAIN+4)==0x0815f711u,"cold title");
 hidden_frames(w,8,8);hidden_frames(w,0,80);
 need(c->busRead32(c,EE_MAIN+4)==0x08211b61u,"cold intro menu");
 hidden_frames(w,8,8);hidden_frames(w,0,80);
 hidden_frames(w,1,8);hidden_frames(w,0,120);
 need(c->busRead32(c,EE_MAIN+4)==0x0817a3a9u,"native cold Continue selection");
 hidden_frames(w,1,1);hidden_frames(w,0,270);
 need(c->busRead32(c,EE_MAIN)==0x08191119u&&c->busRead32(c,EE_MAIN+4)==0x08193c89u,"native Oldale field callbacks");
 uint32_t sb=c->busRead32(c,EE_SB1_PTR);
 need(c->busRead16(c,sb)==10&&c->busRead16(c,sb+2)==2&&c->busRead8(c,sb+4)==2&&c->busRead8(c,sb+5)==2,"actual Oldale Center PC position");

 uint8_t *old=malloc(XGL_N),*tmp=malloc(XGL_N),*bad=malloc(XGL_N);need(old&&tmp&&bad,"diagnostic allocation");
 need(pc_copy_snapshot(w,old,XGL_N)&&!memcmp(old+XGL_FA,w->flash,FLASH)&&private_bytes(argv[4],old,XGL_N),"native frozen prior capture");
 pin(old,XGL_N,"2e2b8d0b33d3fa859003c202910785dcc2f6a7c9d32bc791715b6d14b699414f");
 puts("FROZEN verified native Oldale cold; no further frames until candidate");
 char path[4096],hash[65];need(scanf("%4095s %64s",path,hash)==2,"candidate path and exact hash required");
 uint8_t*next=input(path,XGL_N);pin(next,XGL_N,hash);
 pin(next+XGL_FA,FLASH,"b4c755eeb1dce3f9b62d9e3c6a85efa8d7168ba9a66736a3282ef98320aa96aa");
 need(pc_copy_snapshot(w,tmp,XGL_N)&&!memcmp(tmp,old,XGL_N),"native frozen prior differs");
 need(xgl_guard(id,old,next,XGL_N),"independent native projection guard refused");
 memcpy(bad,next,XGL_N);bad[XGL_FA+FLASH-1]^=1;need(!xgl_guard(id,old,bad,XGL_N),"unreviewed Flash byte accepted");
 memcpy(bad,next,XGL_N);bad[0x10]^=1;need(!xgl_guard(id,old,bad,XGL_N),"unreviewed live RAM byte accepted");
 memcpy(bad,next,XGL_N);bad[XGL_EW+0x100]^=1;need(!xgl_guard(id,old,bad,XGL_N),"unreviewed IWRAM byte accepted");
 need(pc_portal_write(w,next)&&pc_copy_snapshot(w,tmp,XGL_N)&&!memcmp(tmp,next,XGL_N),"native staged full readback differs");
 need(private_bytes(argv[5],tmp,XGL_N),"private staged receipt");
 need(pc_portal_write(w,old)&&pc_copy_snapshot(w,tmp,XGL_N)&&!memcmp(tmp,old,XGL_N),"native rollback full readback differs");
 puts("PASS native paused projection and rollback, exact Flash/EWRAM, untouched IWRAM/LCD, 3 invalid candidate domains refused; no owner publication");return 0;
}
