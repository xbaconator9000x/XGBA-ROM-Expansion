/* Grouped exact native paused-stage/rollback diagnostic; no live owner
 * publication, no route authorization. */
#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
#include "xgba_guest_live_guard.h"
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact diagnostic input");}
int main(int argc,char**argv){
 if(argc!=6)return 2;setvbuf(stdout,NULL,_IOLBF,0);unsigned id=atoi(argv[1]);need(id==2,"exact reviewed guest only");
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+id;w->rom=input(argv[2],profiles[id].size);w->flash=input(argv[3],FLASH);w->flash_size=FLASH;
 pin(w->rom,profiles[id].size,visual_identity(id,false));
 pin(w->flash,FLASH,"354b179144f04da245112562f5d7787b3744f31cda11681d959237a12125efd3");
 XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
 if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
 need(seamless_ee(w),"exact native cold field");
 uint8_t *old=malloc(XGL_N),*tmp=malloc(XGL_N),*bad=malloc(XGL_N);need(old&&tmp&&bad,"diagnostic allocation");
 need(pc_copy_snapshot(w,old,XGL_N)&&!memcmp(old+XGL_FA,w->flash,FLASH)&&private_bytes(argv[4],old,XGL_N),"native frozen prior capture");
 puts("FROZEN native guest; no further frames until candidate");
 char path[4096],hash[65];need(scanf("%4095s %64s",path,hash)==2,"candidate path and exact hash required");
 uint8_t*next=input(path,XGL_N);pin(next,XGL_N,hash);
 pin(next+XGL_FA,FLASH,"80203e8d90e5cc2095a0accfae5c0babf3614534563ff35548c4d0f1aeacf4ff");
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
