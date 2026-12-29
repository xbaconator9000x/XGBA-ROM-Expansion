/* R149 scoped H&S→RR native return on exact reviewed selectors. */
#define XGBA_RR_PORTAL_PROFILE_SHA "05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232"
#define XGBA_GG_PORTAL_PROFILE_SHA "0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677"
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
static void ghost_field(struct World*w,bool boarded){
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008u);
 need(sb>=0x02000000u&&sb<=0x02040000u-0x3d68u&&!(sb&3)&&
      c->busRead16(c,sb)==25&&c->busRead16(c,sb+2)==(boarded?13:14)&&c->busRead16(c,sb+4)==3&&
      c->busRead32(c,0x030030f0)==0x08056535&&c->busRead32(c,0x030030f4)==0x080565b5&&
      !!w->device.tardis_inside==boarded&&native_tardis_oam(w,3)>=0,"actual native Ghost source field differs");
 if(boarded)need(c->busRead32(c,0x020370b8u)==x3_scratch(3,7),"actual native selected Ghost→H&S scratch differs");
}
int main(int argc,char**argv){
 if(argc!=9)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 uint8_t *rr=input(argv[1],32u<<20),*gg=input(argv[2],32u<<20),*rf=input(argv[3],FLASH),*gf=input(argv[4],FLASH);
 pin(rr,32u<<20,XGBA_RR_PORTAL_PROFILE_SHA);pin(gg,32u<<20,XGBA_GG_PORTAL_PROFILE_SHA);
 pin(rf,FLASH,"0b765500345713c2b940893c45be110d3b5b26963e757b55fc26fe7e37a95c76");
 pin(gf,FLASH,"f2357d2f4cb3a9fda3c54744193a78ba2caa013687204f593727e9e2487bd8b6");
 need(!atomic_flag_test_and_set(&api_busy),"diagnostic host busy");
 struct Session*s=calloc(1,sizeof *s);need(s!=NULL,"diagnostic host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 struct World*h=s->world+7,*r=s->world+6,*g=s->world+3;
 r->rom=rr;r->flash=rf;r->flash_size=FLASH;g->rom=gg;g->flash=gf;g->flash_size=FLASH;
 for(unsigned id=3;id<=6;id+=3){
  struct World*w=s->world+id;XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,id);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  if(id==6){static const unsigned keys[]={0,8,0,1,0,1,0,1,0,1,0},frames[]={900,15,60,8,140,12,75,10,155,10,395};
   for(unsigned j=0;j<sizeof keys/sizeof *keys;j++)hidden_frames(w,keys[j],frames[j]);
   need(pc_portal_cold_active(w,1),"exact returned RR native field refused");
   w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;hidden_frames(w,64,8);hidden_frames(w,0,30);
   for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
   need(pc_portal_field(w,1,true),"RR dormant boarding refused");dump(w,"rr-boarded.bin");
  }else{
   hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);hidden_frames(w,1,1);hidden_frames(w,0,24);hidden_frames(w,0,180);
   for(unsigned j=0;j<8;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
   for(unsigned j=0;j<12;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
   for(unsigned j=0;j<6;j++){hidden_frames(w,2,1);hidden_frames(w,0,24);}hidden_frames(w,0,100);
   ghost_field(w,false);dump(w,"gg-cold.bin");
  }
  w->warmed=true;w->entered=true;
 }
 h->rom=input(argv[5],32u<<20);h->flash=input(argv[6],FLASH);h->flash_size=FLASH;
 pin(h->rom,32u<<20,"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f");
 pin(h->flash,FLASH,"8c71c0770b6365a7aac21789dfc1fdab4256df941e165e4a241e81d9a8ef4fc6");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 dump(g,"gg-before.bin");
 uint8_t *before=input("rr-boarded.bin",XGBA_PC_SNAPSHOT_BYTES),*other=input("gg-before.bin",XGBA_PC_SNAPSHOT_BYTES);
 uint8_t owner_sha[32],fsha[32],snapsha[32];owner_hash(argv[7],argv[8],owner_sha);
 struct X3Lineage lineage;need(x3_initial(&lineage,7,1,55,owner_sha),"initial owner lineage");
 hashes(before,fsha,snapsha);need(x3_register_cold(&lineage,6,xpg32(before+0x370b8),fsha,snapsha),"RR exact cold lineage");
 /* Only H&S is the newly recovered active source in this host. */
 s->active=7;s->generation=1;s->seamless=true;s->configured=(1u<<6)|(1u<<7);h->warmed=h->entered=true;
 XgbaTardisDisarm(&r->device);h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=0;
 need(XgbaTardisArm(&h->device,h->digest,1u<<6,s->generation),"H&S only authorized RR route");
 puts("R149 THREE RESIDENT contexts, active H&S, RR exact cold lineage, GG isolated");
 char op[16],arg[4096];unsigned n;bool frozen=false,staged=false,committed=false,saved=false;
 uint8_t *src=NULL,*candidate=NULL,*departure=NULL,*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp!=NULL,"snapshot allocation");
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(committed?r:h,arg);continue;}
  if(!strcmp(op,"shot")){need(pc_copy_snapshot(committed?r:h,tmp,XGBA_PC_SNAPSHOT_BYTES),"LCD snapshot");FILE*f=fopen("active-shot.ppm","wb");need(f!=NULL,"shot");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"shot");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(!frozen&&!staged&&!committed&&XgbaTardisTake(&h->device,&req)&&req.target==6&&req.generation==1&&!memcmp(req.source_sha256,h->digest,32)&&h->device.tardis_inside,"native Johto RR return request refused");
   need(!XgbaTardisTake(&h->device,&req),"duplicate request");
   hs_field(h,true);need(h->core->busRead16(h->core,0x02001780)==14&&h->core->busRead16(h->core,0x02001782)==6,"exact native source selection");
   dump(h,"hns-request.bin");dump(r,"rr-frozen.bin");dump(g,"gg-frozen.bin");
   src=input("hns-request.bin",XGBA_PC_SNAPSHOT_BYTES);
   need(matches(r,before,tmp)&&matches(g,other,tmp),"dormant peers changed before request");
   unsigned previous=99;hashes(before,fsha,snapsha);
   need(x3_validate(&lineage,6,1,55,owner_sha,xpg32(before+0x370b8),fsha,snapsha,&previous)&&!previous,"cold native departure lineage refused");
   frozen=true;puts("PASS H&S native RR request, exact cold lineage admission; frozen awaiting owner plan");continue;
  }
  if(!strcmp(op,"stage")){
   need(frozen&&!staged&&!committed&&scanf("%4095s",arg)==1,"stage args");
   candidate=input(arg,XGBA_PC_SNAPSHOT_BYTES);
   unsigned sa[14];uint32_t gen;need(xpg_bank(src+XGBA_PC_FLASH_AT,xhb_len,sa,&gen),"H&S source bank");
   const uint8_t*trainer=src+XGBA_PC_FLASH_AT+sa[0];unsigned hs2;
   need(xhb_ptr(xpg32(src+XGBA_PC_EW+0x41d4),14,&hs2)&&!memcmp(src+hs2,trainer,14),"source live trainer differs");
   rr_trainer(before,trainer);rr_trainer(candidate,trainer);
   need(xgba_pc_joint_guard_portal(1,before,candidate,XGBA_PC_SNAPSHOT_BYTES)&&matches(h,src,tmp)&&matches(r,before,tmp)&&matches(g,other,tmp),"combined guard or frozen peer refused");
   if(memcmp(before,candidate,XGBA_PC_SNAPSHOT_BYTES)){
    bool ok=pc_portal_write(r,candidate)&&matches(r,candidate,tmp);
    if(!ok){need(pc_portal_write(r,before)&&matches(r,before,tmp),"unsafe rollback");fail("RR stage refused");}
   }
   need(matches(r,candidate,tmp)&&matches(h,src,tmp)&&matches(g,other,tmp),"native staged readback refused");
   dump(r,"rr-staged.bin");staged=true;puts("PASS combined RR stage readback; awaiting durable owner publication");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!committed&&pc_portal_write(r,before)&&matches(r,before,tmp)&&matches(h,src,tmp)&&matches(g,other,tmp),"unsafe rollback");
   dump(r,"rr-rollback.bin");puts("ROLLBACK exact");break;
  }
  if(!strcmp(op,"commit")){
   char hexsha[65];uint8_t next[32];need(staged&&!committed&&scanf("%4095s %64s",arg,hexsha)==2,"commit args");owner_hash(arg,hexsha,next);
   need(matches(r,candidate,tmp)&&matches(h,src,tmp)&&matches(g,other,tmp)&&x3_publish(&lineage,6,1,55,owner_sha,next),"owner lineage publication refused");
   memcpy(owner_sha,next,32);
   XgbaTardisDisarm(&h->device);h->device.tardis_walk_phase=1;
   s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;
   s->pending_source=7;s->pending_dest=6;s->pending_generation=1;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){
    if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){
     need(pc_copy_snapshot(h,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp+XGBA_PC_FLASH_AT,src+XGBA_PC_FLASH_AT,FLASH),"source Flash at actual midpoint differs");
     hashes(tmp,fsha,snapsha);need(x3_freeze(&lineage,7,6,1,xpg32(tmp+0x1780),fsha,snapsha),"actual midpoint lineage freeze refused");
     dump(h,"hns-departure.bin");puts("PASS actual midpoint per-world departure frozen route 7 peer 6 host 1");
    }
    warp_frame(s);
   }
   for(unsigned j=0;j<180&&r->device.tardis_inside;j++)hidden_frames(r,0,1);
   hidden_frames(r,0,30);need(!r->device.tardis_inside&&s->active==6&&s->generation==2&&lineage.active==6&&lineage.host==2,"native RR walkout refused");
   departure=input("hns-departure.bin",XGBA_PC_SNAPSHOT_BYTES);need(matches(h,departure,tmp)&&matches(g,other,tmp),"dormant native snapshots changed through walkout");
   dump(r,"rr-arrival.bin");dump(h,"hns-after.bin");dump(g,"gg-after.bin");
   committed=true;puts("PASS same resident RR context, native walkout and actual departure lineage, no reset");continue;
  }
  if(!strcmp(op,"saveack")){
   char hexsha[65];uint8_t next[32];need(committed&&!saved&&scanf("%4095s %64s",arg,hexsha)==2,"save ack args");
   owner_hash(arg,hexsha,next);need(x3_saved(&lineage,6,2,56,owner_sha,next),"ordinary Save owner lineage refused");
   memcpy(owner_sha,next,32);saved=true;puts("PASS actual ordinary RR Save owner lineage advanced to 57");continue;
  }
  if(!strcmp(op,"readmit")){
   struct XgbaTardisRequest q;unsigned previous=0;
   need(saved&&XgbaTardisTake(&r->device,&q)&&q.target==7&&q.generation==2&&!memcmp(q.source_sha256,r->digest,32)&&r->device.tardis_inside&&!XgbaTardisTake(&r->device,&q),"native RR re-admission request absent");
   need(matches(h,departure,tmp)&&matches(g,other,tmp),"exact earlier dormant native peer differs");
   hashes(departure,fsha,snapsha);
   need(x3_validate(&lineage,7,2,57,owner_sha,xpg32(departure+0x1780),fsha,snapsha,&previous)&&previous==6,"same-host prior H&S departure authentication refused");
   dump(r,"rr-readmit-request.bin");dump(h,"hns-readmit-frozen.bin");
   puts("PASS native RR request re-admits prior exact frozen H&S after ordinary Save; no second activation");break;
  }
  if(!strcmp(op,"armreturn")){
   need(saved&&XgbaTardisArm(&r->device,r->digest,1u<<7,2),"second native request arm");r->device.tardis_walk_enabled=1;r->device.tardis_walk_phase=0;continue;
  }
  need(!frozen||committed,"frozen source until transaction resolve");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(committed?r:h,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(committed?r:h,key,1);hidden_frames(committed?r:h,0,24);}else fail("unknown op");
 }
 free(src);free(before);free(candidate);free(other);free(departure);free(tmp);xgba_visual_close((struct XgbaVisual*)s);return 0;
}

