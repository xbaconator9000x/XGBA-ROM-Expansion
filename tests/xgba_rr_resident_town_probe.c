/* Private native resident Ghost→RR handoff. Both cores are prewarmed,
 * destination receives source party only after authenticated guest request.
 * Source remains suspended; no visible boot or title. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
static void rs_shot(struct World*w,const char*path,unsigned shade){
 FILE*f=fopen(path,"wbx");need(f!=NULL,"private LCD refused");
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char p[3];rgb(w->lcd[i],p);for(unsigned k=0;k<3;k++)p[k]=p[k]*shade/16;need(fwrite(p,1,3,f)==3,"LCD write");}
 need(!fclose(f),"LCD close");
}
static bool memeq(struct mCore*c,unsigned addr,const uint8_t*p,unsigned n){
 for(unsigned i=0;i<n;i++)if(c->busRead8(c,addr+i)!=p[i])return false;return true;
}
static bool flash_eq(struct World*w,const uint8_t*data){
 uint8_t*r=flash_now(w);bool equal=!memcmp(r,data,FLASH);free(r);return equal;
}
static void rs_state(struct World*w){
 struct mCore*c=w->core;unsigned p=c->busRead32(c,0x03005008);
 printf("MAP=%08x SB1=%08x",c->busRead32(c,0x02036dfc),p);
 if(p>=0x02000000&&p<0x0203fff8)printf(" POS=%u,%u map=%u,%u party=%u",c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5),c->busRead8(c,0x02024029));
 puts("");fflush(stdout);
}
static void next_frame(struct World*w,const char*dir,unsigned *idx,unsigned shade){
 if(!*dir)return;char name[4096];int k=snprintf(name,sizeof(name),"%s/%06u.ppm",dir,(*idx)++);need(k>0&&k<(int)sizeof(name),"LCD path");rs_shot(w,name,shade);
}
static int box_oam(struct World*w,unsigned id){
 uint32_t gt=id==3?rd32(w->rom+0x5f2f4)-0x08000000u:0xeb1000u;
 uint32_t desc=rd32(w->rom+gt+4*(id==3?152:239))-0x08000000u;
 if(desc>(32u<<20)-36||rd16(w->rom+desc+6)!=2048||rd16(w->rom+desc+8)!=64||rd16(w->rom+desc+10)!=64)return -1;
 uint32_t table=rd32(w->rom+desc+28)-0x08000000u;
 if(table>(32u<<20)-8)return -1;
 uint32_t art=rd32(w->rom+table)-0x08000000u;
 if(art>(32u<<20)-2048)return -1;
 struct mCore*c=w->core;
 if(!(c->busRead16(c,0x04000000u)&0x40))return -1;
 int found=-1;
 for(int i=0;i<128;i++){
  uint32_t off=0x07000000u+8*i;unsigned a=c->busRead16(c,off),b=c->busRead16(c,off+2),tile=c->busRead16(c,off+4)&1023;
  if((a&0x2300)||a>>14||b>>14!=3||tile>960)continue;
  if(memeq(c,0x06010000u+tile*32,w->rom+art,2048)){if(found>=0)return -1;found=i;}
 }
 return found;
}
static void warp_pulse(struct World*w,unsigned id,unsigned start,unsigned end,const char*dir,unsigned*idx){
 for(unsigned e=start;e<end;e++){
  bool hide=e<WARP_SWITCH?((e>=WARP_OUT-20)||(e/20)%2==1):((e<WARP_IN)||((e-WARP_IN)/20)%2==1);
  if(e>=WARP_TOTAL-20)hide=false;
  int o=box_oam(w,id);need(o>=0,"native phonebox OAM uniqueness lost");
  struct GBA*g=w->core->board;need(XgbaSoftwareHideOam(g->video.renderer,hide?o:-1),"native renderer mask refused");
  hidden_frames(w,0,1);XgbaSoftwareHideOam(g->video.renderer,-1);
  unsigned shade=e<WARP_OUT?16:e<=WARP_SWITCH?(WARP_SWITCH-e)*16/(WARP_SWITCH-WARP_OUT):e<WARP_IN?(e-WARP_SWITCH)*16/(WARP_IN-WARP_SWITCH):16;
  if(e%4==0)next_frame(w,dir,idx,shade);
  if(e%20==0||e==WARP_SWITCH)printf("PASS WARP native phonebox OAM=%d hidden=%u frame=%u scene shade=%u\n",o,hide,e,shade);
 }
}
static void warm_rr(struct World*w){
 hidden_frames(w,0,900);hidden_frames(w,8,15);hidden_frames(w,0,60);
 hidden_frames(w,1,8);hidden_frames(w,0,140);hidden_frames(w,1,12);hidden_frames(w,0,75);
 hidden_frames(w,1,10);hidden_frames(w,0,155);hidden_frames(w,1,10);hidden_frames(w,0,395);
 rs_state(w);hidden_frames(w,32,72);hidden_frames(w,0,30);rs_state(w);hidden_frames(w,64,24);hidden_frames(w,0,160);rs_state(w);hidden_frames(w,128,24);hidden_frames(w,0,160);rs_state(w);hidden_frames(w,16,64);hidden_frames(w,0,120);rs_state(w);
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008);
 rs_state(w);need(c->busRead32(c,0x02036dfc)==0x082dd4c0&&sb>=0x02000000&&sb<0x0203f000&&c->busRead16(c,sb)==20&&c->busRead16(c,sb+2)==14&&c->busRead8(c,sb+4)==3&&c->busRead8(c,sb+5)==0,"RR exact Pallet prewarm refused");
 const uint8_t*s=native_section(w->flash,1,0x08012025u);
 need(s&&rd32(s+0x34)==1&&c->busRead8(c,0x02024029)==1&&memeq(c,0x02024284,s+0x38,600)&&memeq(c,sb+0x38,s+0x38,600)&&flash_eq(w,w->flash),"RR prewarm old native party mismatch");

 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
 hidden_frames(w,64,8);hidden_frames(w,0,20);hidden_frames(w,1,8);hidden_frames(w,0,100);
 rs_state(w);need(w->device.tardis_inside,"RR destination native boarding refused");
 puts("PASS RR native resident prewarmed inside destination phonebox with local Cyndaquil");
}
static void commit_native(struct World*source,struct World*dest,const uint8_t*next){
 struct mCore*s=source->core,*d=dest->core;
 const uint8_t*g=native_section(source->flash,1,0x08012025u),*old=native_section(dest->flash,1,0x08012025u),*nn=native_section(next,1,0x08012025u);
 need(g&&old&&nn&&rd32(g+0x34)==1&&rd32(old+0x34)==1&&rd32(nn+0x34)==2,"native party counts");
 uint32_t sb=s->busRead32(s,0x03005008u),db=d->busRead32(d,0x03005008u);
 need(sb>=0x02000000&&sb<0x0203f000&&db>=0x02000000&&db<0x0203f000,"native save block pointers");
 need(memeq(s,0x02024284,g+0x38,100)&&memeq(s,sb+0x38,g+0x38,100)&&flash_eq(source,source->flash),"live canonical source card drift");
 hashcheck(g+0x38,100,"1b1cbb3bbe3162128caedbee104c2ba1119df3830164f9dfe1cdc8c7f2851050");
 need(!memcmp(g+0x38,nn+0x38,8)&&rd16(nn+0x38+32)==252&&!memcmp(old+0x38,nn+0x9c,100),"canonical source identity or local custody drift");
 need(flash_eq(dest,dest->flash)&&d->busRead8(d,0x02024029)==1,"destination not dormant");
 struct LivePlan plan={0};
 for(unsigned j=0;j<4;j++)need(append_change(d,&plan,db+0x34+j,old[0x34+j],nn[0x34+j]),"native party count stale");
 need(append_change(d,&plan,0x02024029,1,2),"native count stale");
 for(unsigned j=0;j<600;j++)need(append_change(d,&plan,db+0x38+j,old[0x38+j],nn[0x38+j])&&append_change(d,&plan,0x02024284+j,old[0x38+j],nn[0x38+j]),"native party alias stale");
 bool ok=d->savedataRestore(d,next,FLASH,true)&&apply_plan(d,&plan,true)&&flash_eq(dest,next)&&memeq(d,0x02024284,nn+0x38,600)&&memeq(d,db+0x38,nn+0x38,600);
 if(!ok){bool restored=d->savedataRestore(d,dest->flash,FLASH,true)&&apply_plan(d,&plan,false)&&flash_eq(dest,dest->flash);need(restored,"native rollback failed");fail("native commit rejected and restored");}
 puts("PASS AUTHENTICATED LIVE FOREIGN ROWLET TRANSFER original PID/OT preserved; original local Cyndaquil retained slot2");
}
static void commit_ghost_return(struct World*dest,const uint8_t*next,const uint8_t*rr){
 struct mCore*d=dest->core;const uint8_t*old=native_section(dest->flash,1,0x08012025u),*nn=native_section(next,1,0x08012025u),*src=native_section(rr,1,0x08012025u);
 need(old&&nn&&src&&rd32(old+0x34)==1&&rd32(nn+0x34)==2&&rd32(src+0x34)==2,"reverse projected party counts");
 need(!memcmp(old+0x38,nn+0x38,100)&&!memcmp(src+0x9c,nn+0x9c,8),"reverse full identity drift");
 uint32_t db=d->busRead32(d,0x03005008);need(db>=0x02000000&&db<0x0203f000,"Ghost native save block");
 need(flash_eq(dest,dest->flash)&&d->busRead8(d,0x02024029)==1,"Ghost destination stale");
 struct LivePlan plan={0};
 for(unsigned j=0;j<4;j++)need(append_change(d,&plan,db+0x34+j,old[0x34+j],nn[0x34+j]),"Ghost party count stale");
 need(append_change(d,&plan,0x02024029,1,2),"Ghost live count stale");
 for(unsigned j=0;j<600;j++)need(append_change(d,&plan,db+0x38+j,old[0x38+j],nn[0x38+j])&&append_change(d,&plan,0x02024284+j,old[0x38+j],nn[0x38+j]),"Ghost party alias stale");
 bool ok=d->savedataRestore(d,next,FLASH,true)&&apply_plan(d,&plan,true)&&flash_eq(dest,next)&&memeq(d,0x02024284,nn+0x38,600)&&memeq(d,db+0x38,nn+0x38,600);
 if(!ok){bool restored=d->savedataRestore(d,dest->flash,FLASH,true)&&apply_plan(d,&plan,false)&&flash_eq(dest,dest->flash);need(restored,"Ghost reverse rollback failed");fail("Ghost reverse commit rejected and restored");}
 puts("PASS FULL TWO-CARD LIVE GHOST RETURN PROJECTION: original Rowlet exact; Cyndaquil origin PID/OT retained");
}
#ifndef XGBA_TOWN_EMBEDDED
int main(int argc,char**argv){
 if(argc!=11&&argc!=13)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World g={0},r={0};g.rom=input(argv[1],32u<<20);g.flash=input(argv[2],FLASH);
 r.rom=input(argv[3],32u<<20);r.flash=input(argv[4],FLASH);uint8_t*next=input(argv[5],FLASH);
 uint8_t*ghost_next=argc==13?input(argv[6],FLASH):NULL;
 const uint8_t*inputs[]={g.rom,g.flash,r.rom,r.flash,next,ghost_next};size_t sizes[]={32u<<20,FLASH,32u<<20,FLASH,FLASH,FLASH};
 unsigned ninputs=ghost_next?6:5;for(unsigned i=0;i<ninputs;i++)hashcheck(inputs[i],sizes[i],argv[1+ninputs+i]);
 if(ghost_next){hashcheck(g.rom,32u<<20,"d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5");hashcheck(ghost_next,FLASH,"85eac04e5e33d267b4babdfba5f45ab59b2a4aea7cde6bd9257c48dd3a0651a2");}
 g.flash_size=r.flash_size=FLASH;XgbaProviderSha256(g.rom,32u<<20,g.digest);XgbaProviderSha256(r.rom,32u<<20,r.digest);
 mount(&r,6);r.core->rtc.override=RTC_FIXED;r.core->rtc.value=1797991200000LL;warm_rr(&r);
 mount(&g,3);g.core->rtc.override=RTC_FIXED;g.core->rtc.value=1797991200000LL;
 g.device.tardis_walk_enabled=1;g.device.tardis_walk_phase=0;need(XgbaTardisArm(&g.device,g.digest,1u<<6,1),"arm authenticated native request");
 struct World*active=&g;bool traveled=false,return_armed=false,returned=false;unsigned idx=0,fcount=0;char op[16],arg[4096],dir[4096]={0};unsigned n;
 uint8_t *source_state=NULL,*source_check=NULL;size_t source_sz=0;
 uint8_t *return_flash=NULL,*return_state=NULL,*return_check=NULL;size_t return_sz=0;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"p")){rs_state(active);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot file");rs_shot(active,arg,16);continue;}
  if(!strcmp(op,"record")){need(scanf("%4095s",dir)==1,"record dir");continue;}
  if(!strcmp(op,"stop")){*dir=0;continue;}
  if(!strcmp(op,"video-dump")){need(scanf("%4095s",arg)==1,"video dump path");FILE*f=fopen(arg,"wbx");need(f!=NULL,"dump refused");const unsigned regions[][2]={{0x06000000,0x06018000},{0x07000000,0x07000400},{0x05000000,0x05000400}};for(unsigned j=0;j<3;j++)for(unsigned a=regions[j][0];a<regions[j][1];a++){unsigned char v=active->core->busRead8(active->core,a);need(fwrite(&v,1,1,f)==1,"video dump write");}need(!fclose(f),"dump close");continue;}
  if(!strcmp(op,"dump")){need(scanf("%4095s",arg)==1,"dump path");FILE*f=fopen(arg,"wbx");need(f!=NULL,"dump refused");for(unsigned a=0x02000000;a<0x02040000;a++){unsigned char v=active->core->busRead8(active->core,a);need(fwrite(&v,1,1,f)==1,"dump write");}need(!fclose(f),"dump close");continue;}
  if(!strcmp(op,"native-save")){
   need(traveled&&active==&r&&scanf("%4095s",arg)==1,"native save receipt arguments");
   uint8_t*raw=flash_now(&r);
   const uint8_t*a=native_section(next,1,0x08012025u),*b=native_section(raw,1,0x08012025u);
   need(a&&b&&rd32(b+0xffc)>rd32(a+0xffc)&&rd32(b+0x34)==2&&!memcmp(a+0x38,b+0x38,200),"native Save did not preserve exact two party cards");
   uint32_t sb=r.core->busRead32(r.core,0x03005008);
   need(r.core->busRead32(r.core,0x02036dfc)==0x082dd4c0&&rd16(b)==r.core->busRead16(r.core,sb)&&rd16(b+2)==r.core->busRead16(r.core,sb+2)&&b[4]==3&&b[5]==0,"native town Save position drift");
   need(g.core->saveState(g.core,source_check)&&!memcmp(source_state,source_check,source_sz)&&flash_eq(&g,g.flash),"source drift during native destination Save");
   need(private_bytes(arg,raw,FLASH),"native Save receipt refused");showhash("native destination ordinary Save exact party",raw);free(raw);continue;
  }
  /* Explicit private diagnostic only. Production full-party routing must
   * refuse until Cyndaquil has a proven destination binding. Save the entire
   * unmodified native RR Flash before arming this visibly limited route. */
  if(!strcmp(op,"escrow-return")||!strcmp(op,"full-return")){
   need((!strcmp(op,"full-return"))==(ghost_next!=NULL),"explicit binding required for full return");
   need(traveled&&active==&r&&!return_armed&&scanf("%4095s",arg)==1,"private return arguments");
   return_flash=flash_now(&r);
   hashcheck(return_flash,FLASH,"2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec");
   const uint8_t*a=native_section(next,1,0x08012025u),*b=native_section(return_flash,1,0x08012025u);
   uint32_t sb=r.core->busRead32(r.core,0x03005008);
   need(a&&b&&rd32(b+0x34)==2&&!memcmp(a+0x38,b+0x38,200)&&rd16(b+0x9c+32)==155&&rd16(b+0x9c+34)==139,"exact return custody drift");
   need(memeq(r.core,0x02024284,b+0x38,600)&&memeq(r.core,sb+0x38,b+0x38,600),"return live party aliases drift");
   need(g.core->saveState(g.core,source_check)&&!memcmp(source_state,source_check,source_sz)&&flash_eq(&g,g.flash),"dormant Ghost drift before return");
   need(private_bytes(arg,return_flash,FLASH),"escrow receipt must persist before private route");
   uint8_t *persisted=input(arg,FLASH);need(!memcmp(persisted,return_flash,FLASH),"escrow receipt readback");free(persisted);
   r.device.tardis_walk_phase=0;need(XgbaTardisArm(&r.device,r.digest,1u<<3,2),"arm private escrow route");
   return_armed=true;puts(ghost_next?"PRIVATE TWO-CARD RETURN: RR canonical custody persisted before native projection":"LIMITED PRIVATE ESCROW: Cyndaquil and held item retained in exact RR Flash; not native Ghost party");continue;
  }
  if(!strcmp(op,"return-verify")){
   need(returned&&active==&g&&r.core->saveState(r.core,return_check)&&!memcmp(return_state,return_check,return_sz)&&flash_eq(&r,return_flash)&&flash_eq(&g,ghost_next?ghost_next:g.flash),"return suspended source/Flash drift");
   uint32_t sb=g.core->busRead32(g.core,0x03005008);const uint8_t*a=native_section(ghost_next?ghost_next:g.flash,1,0x08012025u);
   unsigned count=ghost_next?2:1;need(a&&rd32(a+0x34)==count&&g.core->busRead8(g.core,0x02024029)==count&&memeq(g.core,0x02024284,a+0x38,600)&&memeq(g.core,sb+0x38,a+0x38,600),"native restored Ghost Rowlet drift");
   puts(ghost_next?"PASS FULL NATIVE RETURN PARTY ALIASES: both records exact, RR source suspended":"PASS LIMITED NATIVE RETURN: exact Rowlet restored; complete RR source save and both cards retained, Cyndaquil not projected into Ghost");continue;
  }
  if(!strcmp(op,"ghost-save")){
   need(ghost_next&&returned&&active==&g&&scanf("%4095s",arg)==1,"Ghost native save receipt arguments");
   uint8_t*raw=flash_now(&g);const uint8_t*a=native_section(ghost_next,1,0x08012025u),*b=native_section(raw,1,0x08012025u);
   need(a&&b&&rd32(b+0xffc)>rd32(a+0xffc)&&rd32(b+0x34)==2&&!memcmp(a+0x38,b+0x38,200),"Ghost ordinary Save lost two-party records");
   uint32_t sb=g.core->busRead32(g.core,0x03005008);
   need(memeq(g.core,0x02024284,b+0x38,600)&&memeq(g.core,sb+0x38,b+0x38,600)&&r.core->saveState(r.core,return_check)&&!memcmp(return_state,return_check,return_sz)&&flash_eq(&r,return_flash),"Ghost Save aliases or suspended RR drift");
   need(private_bytes(arg,raw,FLASH),"Ghost normal Save receipt refused");showhash("Ghost ordinary native two-card Save",raw);free(raw);continue;
  }
  if(!strcmp(op,"verify")){need(traveled&&g.core->saveState(g.core,source_check)&&!memcmp(source_state,source_check,source_sz)&&flash_eq(&g,g.flash)&&flash_eq(&r,next),"native source suspension or diagnostic Flash changed");puts("PASS SAME-PROCESS SOURCE SUSPENDED EXACT, NATIVE DESTINATION FLASH EXACT");continue;}
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  unsigned total=!strcmp(op,"tap")?n*25:n;need(!strcmp(op,"tap")||!strcmp(op,"step"),"unknown op");
  for(unsigned i=0;i<total;i++){
   unsigned k=!strcmp(op,"tap")?(i%25?0:key):key;
   hidden_frames(active,k,1);if(++fcount%4==0)next_frame(active,dir,&idx,16);
   struct XgbaTardisRequest req={0};
   if(active==&r&&return_armed&&!returned&&XgbaTardisTake(&r.device,&req)){
    need(req.target==3&&req.generation==2&&!memcmp(req.source_sha256,r.digest,32),"reverse native request mismatch");
    need(!XgbaTardisTake(&r.device,&req),"duplicate reverse request");
    need(g.device.tardis_inside&&r.device.tardis_inside&&flash_eq(&r,return_flash)&&flash_eq(&g,g.flash),"reverse native boarding/custody drift");
    need(g.core->saveState(g.core,source_check)&&!memcmp(source_state,source_check,source_sz),"dormant Ghost changed");
    r.device.tardis_walk_phase=1;need(box_oam(&r,6)>=0&&box_oam(&g,3)>=0,"reverse exact phonebox missing");
    warp_pulse(&r,6,0,WARP_SWITCH,dir,&idx);return_sz=r.core->stateSize(r.core);return_state=malloc(return_sz);return_check=malloc(return_sz);
    need(return_state&&return_check&&r.core->saveState(r.core,return_state),"suspend RR source");
    if(ghost_next)commit_ghost_return(&g,ghost_next,return_flash);
    active=&g;returned=true;warp_pulse(&g,3,WARP_SWITCH,WARP_TOTAL,dir,&idx);g.device.tardis_walk_phase=2;
    for(unsigned ef=0;ef<180&&g.device.tardis_inside;ef++){hidden_frames(&g,0,1);if(ef%4==0)next_frame(&g,dir,&idx,16);}
    need(!g.device.tardis_inside,"Ghost walk-out timeout");uint32_t arrived=g.core->busRead32(g.core,0x03005008);
    need(g.core->busRead16(g.core,arrived)==25&&g.core->busRead16(g.core,arrived+2)==14,"Ghost native exit tile mismatch");
    puts("PASS NATIVE REVERSE WALK-OUT: no initialization or Continue after reverse request");break;
   }
   if(active==&g&&!traveled&&XgbaTardisTake(&g.device,&req)){
    need(!traveled&&req.target==6&&req.generation==1&&!memcmp(req.source_sha256,g.digest,32),"native request mismatch");
    need(!XgbaTardisTake(&g.device,&req),"duplicate travel request");
    need(g.device.tardis_inside&&r.device.tardis_inside,"native boarding acknowledgement refused");g.device.tardis_walk_phase=1;need(box_oam(&g,3)>=0&&box_oam(&r,6)>=0,"exact native phoneboxes unavailable");commit_native(&g,&r,next);warp_pulse(&g,3,0,WARP_SWITCH,dir,&idx);source_sz=g.core->stateSize(g.core);source_state=malloc(source_sz);source_check=malloc(source_sz);need(source_state&&source_check&&g.core->saveState(g.core,source_state),"suspend source");
    /* Continuous display transition using only actual resident LCD images. */
    active=&r;traveled=true;warp_pulse(&r,6,WARP_SWITCH,WARP_TOTAL,dir,&idx);r.device.tardis_walk_phase=2;for(unsigned ef=0;ef<180&&r.device.tardis_inside;ef++){hidden_frames(&r,0,1);if(ef%4==0)next_frame(&r,dir,&idx,16);}need(!r.device.tardis_inside,"RR native walk-out timeout");uint32_t arrived=r.core->busRead32(r.core,0x03005008);need(r.core->busRead16(r.core,arrived)==20&&r.core->busRead16(r.core,arrived+2)==14,"native exit tile mismatch");puts("PASS NATIVE DESTINATION WALK-OUT");
    puts("PASS RESIDENT DISPLAY HANDOFF: no initialization or Continue after guest request");break; /* Do not forward the source confirmation input into RR. */
   }
  }
  rs_state(active);
 }
 need(traveled,"no authenticated route witnessed");
 g.core->deinit(g.core);r.core->deinit(r.core);free(source_state);free(source_check);free(return_flash);free(return_state);free(return_check);free(ghost_next);free(g.rom);free(r.rom);free(g.flash);free(r.flash);free(g.lcd);free(r.lcd);free(next);return 0;
}

#endif
