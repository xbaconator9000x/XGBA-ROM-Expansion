/* Exact private one-way GG -> new native EE prewarmed transaction witness.
 * Actual native requests, real resident fade/walk-out; no raw assets bundled.
 * The canonical projection must be recomputed from the live source normal
 * Save by the audited Python bridge before preparing the target. */
#define main xgba_existing_coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
#define START_GG "19bc55787011b2ba815d789cb2e5c460b1d939e408cfddccefd6eef0269a64cc"
#define DEPARTURE "b8b31f6d18e19c1814f335b68f6958e766848ed5a78bc86bbb8454fe5b68c0b6"
#define PROJECTED "a5a36c0c25c8d94a683903a20b50f474fa21de95fe2566cd966b05dc6ffc0d16"
#define ROM_GG "fd06bbca66a803e350d63bca96b08158b57b04c9c58f1b8628f3ded3b033da8b"
#define ROM_EE "5dff3c78f16bb2784029fb7f623592f343f24b38197bc0b8998b77b4ef1143c3"
static bool same_sha(const uint8_t*b,size_t n,const char*want){uint8_t d[32];char h[65];XgbaProviderSha256(b,n,d);hex(d,h);return !strcmp(h,want);}
static void load_w(struct World*w,unsigned id,const char*rom,const char*save,const char*romsha,const char*savesha){
 w->rom=input(rom,profiles[id].size);w->flash=input(save,FLASH);w->flash_size=FLASH;
 need(same_sha(w->rom,profiles[id].size,romsha)&&same_sha(w->flash,FLASH,savesha),"exact candidate/seed mismatch");
 XgbaProviderSha256(w->rom,profiles[id].size,w->digest);mount(w,id);
 w->entered=true;w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
}
static void field(struct Session*s){
 struct World*w=s->world+s->active;struct mCore*c=w->core;
 unsigned ee=s->active==2,b=c->busRead32(c,ee?0x030051d4:0x03005008);
 printf("FIELD %s pos=%u,%u map=%u,%u cb=%08x/%08x count=%u inside=%u OAM=%d\n",profiles[s->active].name,c->busRead16(c,b),c->busRead16(c,b+2),c->busRead8(c,b+4),c->busRead8(c,b+5),c->busRead32(c,ee?0x030066d0:UB_CB1),c->busRead32(c,ee?0x030066d4:UB_CB2),c->busRead8(c,ee?EE_PARTY_COUNT:0x02024029),w->device.tardis_inside,native_tardis_oam(w,s->active));
}
static void press(struct World*w,unsigned k,unsigned n){hidden_frames(w,k,n);}
static void cold_ee(struct World*w){
 press(w,0,1000);press(w,8,1);press(w,0,100);press(w,1,1);press(w,0,150);press(w,1,1);press(w,0,150);press(w,1,1);press(w,0,600);
 struct mCore*c=w->core;unsigned b=c->busRead32(c,EE_SB1_PTR),z=c->busRead32(c,0x030051d0);
 const uint8_t*sb1=native_section(w->flash,1,0x08012025),*sb2=native_section(w->flash,0,0x08012025);
 need(sb1&&sb2&&c->busRead32(c,EE_MAIN)==0x08190f61&&c->busRead32(c,EE_MAIN+4)==0x08193ad1,"native EE callbacks drift");
 need(c->busRead16(c,b)==2&&c->busRead16(c,b+2)==17&&c->busRead8(c,b+4)==0&&c->busRead8(c,b+5)==9&&c->busRead8(c,EE_PARTY_COUNT)==1,"native EE arrival/party count");
 for(unsigned i=0;i<100;i++)need(c->busRead8(c,EE_PARTIES+i)==sb1[0x238+i],"native EE party projection differs");
 for(unsigned i=0;i<14;i++)need(c->busRead8(c,z+i)==sb2[i],"native EE trainer differs");
 unsigned key=c->busRead16(c,z+0xac),fk=rd16(sb2+0xac);
 for(unsigned i=0;i<16;i++){unsigned at=0x650+4*i;
  need(c->busRead16(c,b+at)==rd16(sb1+at)&&(c->busRead16(c,b+at+2)^key)==(rd16(sb1+at+2)^fk),"native EE bag differs");
 }
 uint8_t*actual=clone_flash(w);need(actual&&!memcmp(actual,w->flash,FLASH),"prewarm changes native target Flash");free(actual);
 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
 press(w,64,8);press(w,0,30);
 for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){press(w,1,1);press(w,0,120);}
 need(w->device.tardis_inside&&native_tardis_oam(w,2)>=0,"native EE boarding refused");
 w->warmed=true;
}
int main(int argc,char**argv){
 need(argc==4,"usage: GG.gba source-fixture.sav EE.gba");mLogSetDefaultLogger(&logger);
 struct Session s={0};s.configured=1u<<3;s.active=3;s.object_warp=s.inside_warp=true;
 struct World*g=s.world+3;load_w(g,3,argv[1],argv[2],ROM_GG,START_GG);
 g->device.tardis_walk_enabled=1;g->warmed=true;
 press(g,0,300);press(g,8,1);press(g,0,30);press(g,1,1);press(g,0,180);press(g,1,8);press(g,0,600);press(g,1,12);press(g,0,600);press(g,2,6);press(g,0,100);field(&s);
 char line[L],p[256],q[256],r[256];unsigned k,n;bool prepared=false;
 while(fgets(line,sizeof line,stdin)){
  if(sscanf(line,"step %u %u",&k,&n)==2){
   need(k<1024&&n<=3000,"step bounds");
   if(s.active==2&&!s.warp_frames&&!s.exiting){s.configured=1u<<2;XgbaTardisDisarm(&s.world[2].device);}
   advance(&s,k,n);field(&s);
  }else if(sscanf(line,"shot %255s",p)==1)need(shot(&s,p),"shot failed");
  else if(sscanf(line,"flash %255s",p)==1){uint8_t*f=clone_flash(s.world+s.active);need(f&&private_bytes(p,f,FLASH),"Flash clone failed");free(f);}
  else if(sscanf(line,"prepare %255s %255s %255s",p,q,r)==3){
   need(!prepared&&s.active==3&&!strcmp(q,DEPARTURE)&&!strcmp(r,PROJECTED),"unreviewed exact one-way prepare");
   uint8_t*f=clone_flash(g);need(f&&same_sha(f,FLASH,q),"source actual normal Save differs from projection input");free(g->flash);g->flash=f;
   struct mCore*c=g->core;unsigned b=c->busRead32(c,0x03005008),z=c->busRead32(c,0x0300500c);
   const uint8_t*sb1=native_section(f,1,0x08012025),*sb2=native_section(f,0,0x08012025);
   need(sb1&&sb2&&c->busRead16(c,b)==25&&c->busRead16(c,b+2)==14&&c->busRead8(c,b+4)==3&&c->busRead8(c,b+5)==0,"native GG source portal required");
   for(unsigned i=0;i<100;i++)need(c->busRead8(c,0x02024284+i)==sb1[0x38+i],"native GG source live card differs");
   for(unsigned i=0;i<14;i++)need(c->busRead8(c,z+i)==sb2[i],"native GG trainer differs");
   unsigned key=c->busRead16(c,z+0xf20),fk=rd16(sb2+0xf20);
   for(unsigned i=0;i<13;i++){unsigned at=0x430+4*i;need(c->busRead16(c,b+at)==rd16(sb1+at)&&(c->busRead16(c,b+at+2)^key)==(rd16(sb1+at+2)^fk),"native GG live common bag differs");}
   struct World*e=s.world+2;load_w(e,2,argv[3],p,ROM_EE,r);cold_ee(e);s.configured|=1u<<2;activate(&s,3);prepared=true;puts("PREPARED reviewed native source and destination, target boarded before request");
  }else if(!strncmp(line,"field",5))field(&s);
  else if(!strncmp(line,"quit",4))break;
  fflush(stdout);
 }
 return 0;
}
