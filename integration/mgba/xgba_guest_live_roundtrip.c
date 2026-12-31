/* Grouped exact native paused-stage/rollback diagnostic; no live owner
 * publication, no route authorization. */
#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
#include "xgba_guest_live_guard.h"
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact diagnostic input");}
int main(int argc,char**argv){
 if(argc!=6)return 2;setvbuf(stdout,NULL,_IOLBF,0);unsigned id=atoi(argv[1]);need(id==1||id==4||id==5,"exact reviewed guest only");
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+id;w->rom=input(argv[2],profiles[id].size);w->flash=input(argv[3],FLASH);w->flash_size=FLASH;
 pin(w->rom,profiles[id].size,visual_identity(id,false));
 pin(w->flash,FLASH,id==1?"021a2b121b474d013c01f8d68a43381fa8d1275a93362df7bc0f20b3b1e51cc1":id==4?"25ca1a2afb2f469d8f04cd63f638459ad5c0120b5ec04b16780d759e8e6f6c66":"92111cb5cb157c179fda384f2f118a55a8b9aa8c1ecfa552703ccafeecbb6686");
 XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
 if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
 need(id==1?seamless_firered(w):id==4?seamless_unbound(w):seamless_odyssey(w),"exact native cold field");
 uint8_t *old=malloc(XGL_N),*tmp=malloc(XGL_N),*bad=malloc(XGL_N);need(old&&tmp&&bad,"diagnostic allocation");
 need(pc_copy_snapshot(w,old,XGL_N)&&!memcmp(old+XGL_FA,w->flash,FLASH)&&private_bytes(argv[4],old,XGL_N),"native frozen prior capture");
 puts("FROZEN native guest; no further frames until candidate");
 char path[4096],hash[65];need(scanf("%4095s %64s",path,hash)==2,"candidate path and exact hash required");
 uint8_t*next=input(path,XGL_N);pin(next,XGL_N,hash);
 pin(next+XGL_FA,FLASH,id==1?"22e4b54de75b54e25ea98a6223d14513cbfddfc3463a257e931a0ceba03aeded":id==4?"785a30b54762f729f72e10131561a3e1694756085ba201dd33c2f7fe8e6c1cf7":"63a7a6fa116820a0111f3da601bfa73ed03b5cfb403916cd398f9530cccd0f0a");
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
