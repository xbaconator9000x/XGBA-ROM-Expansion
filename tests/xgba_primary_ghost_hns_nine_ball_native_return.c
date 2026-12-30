/* R159 exact primary native Ghost → H&S with healed Spiritle and nine-ball ledger. */
#define XGBA_RR_PORTAL_PROFILE_SHA "05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232"
#define XGBA_GG_PORTAL_PROFILE_SHA "0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677"
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
static void player(unsigned id,const uint8_t*raw,const uint8_t*t){
 unsigned sec[14],sb2;uint32_t gen;
 need(xpg_bank(raw+XGBA_PC_FLASH_AT,id==7?xhb_len:id==6?xpg_rr:xpg_gg,sec,&gen)&&
      xj_span(xpg32(raw+XGBA_PC_EW+(id==7?0x41d4:0x500c)),14,&sb2)&&
      !memcmp(raw+XGBA_PC_FLASH_AT+sec[0],t,14)&&!memcmp(raw+sb2,t,14),"exact same-player native field");
}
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
 pin(rr,32u<<20,pc_profiles[0].rom);pin(gg,32u<<20,pc_profiles[1].rom);
 pin(rf,FLASH,"f65bd6da7686b6a6f9e82ab20c54d642eaf64cacb7619072282d3118d09f9259");
 pin(gf,FLASH,"7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d");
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
 pin(h->flash,FLASH,"06f9dda07122354bc65518b31ce2f674bf82d1e761a5f0c559f4377d7660e7b8");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=1;hidden_frames(h,64,1);hidden_frames(h,0,20);
 for(unsigned j=0;j<6&&!h->device.tardis_inside;j++){hidden_frames(h,1,1);hidden_frames(h,0,120);}
 hs_field(h,true);h->warmed=h->entered=true;dump(h,"hns-boarded.bin");
 uint8_t *before=input("hns-boarded.bin",XGBA_PC_SNAPSHOT_BYTES),*other=input("rr-boarded.bin",XGBA_PC_SNAPSHOT_BYTES);
 uint8_t owner_sha[32],fsha[32],snapsha[32];owner_hash(argv[7],argv[8],owner_sha);
 struct X3Lineage lineage;need(x3_initial(&lineage,3,1,69,owner_sha),"initial actual Ghost owner lineage");
 hashes(before,fsha,snapsha);need(x3_register_cold(&lineage,7,xpg32(before+0x1780),fsha,snapsha),"H&S exact cold lineage");
 hashes(other,fsha,snapsha);need(x3_register_cold(&lineage,6,xpg32(other+0x370b8),fsha,snapsha),"RR exact cold lineage");
 s->active=3;s->generation=1;s->configured=(1u<<3)|(1u<<7);s->seamless=true;s->inside_warp=true;
 XgbaTardisDisarm(&r->device);XgbaTardisDisarm(&h->device);
 g->device.tardis_walk_enabled=1;g->device.tardis_walk_phase=0;
 need(XgbaTardisArm(&g->device,g->digest,1u<<7,s->generation),"native Ghost only authorized H&S route");
 puts("R159 THREE RESIDENT contexts, actual Ghost primary, exact common H&S mount");
 char op[16],arg[4096];unsigned n;bool frozen=false,staged=false,committed=false,saved=false;
 uint8_t *src=NULL,*candidate=NULL,*departure=NULL,*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp!=NULL,"snapshot allocation");
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(committed?h:g,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(committed?h:g,tmp,XGBA_PC_SNAPSHOT_BYTES),"LCD snapshot");FILE*f=fopen(arg,"wbx");need(f!=NULL,"shot");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"shot");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(!frozen&&!staged&&!committed&&XgbaTardisTake(&g->device,&req)&&req.target==7&&req.generation==1&&!memcmp(req.source_sha256,g->digest,32)&&g->device.tardis_inside,"native Ghost H&S request refused");
   need(!XgbaTardisTake(&g->device,&req),"duplicate request");ghost_field(g,true);
   dump(g,"gg-request.bin");dump(h,"hns-frozen.bin");dump(r,"rr-frozen.bin");src=input("gg-request.bin",XGBA_PC_SNAPSHOT_BYTES);
   need(matches(h,before,tmp)&&matches(r,other,tmp),"dormant peers changed before request");unsigned previous=99;hashes(before,fsha,snapsha);
   need(x3_validate(&lineage,7,1,69,owner_sha,xpg32(before+0x1780),fsha,snapsha,&previous)&&!previous,"actual H&S cold lineage refused");
   frozen=true;puts("PASS actual native Ghost→H&S request; exact dormant target frozen");continue;
  }
  if(!strcmp(op,"stage")){
   need(frozen&&!staged&&!committed&&scanf("%4095s",arg)==1,"stage args");candidate=input(arg,XGBA_PC_SNAPSHOT_BYTES);
   unsigned sa[14];uint32_t gen;need(xpg_bank(src+XGBA_PC_FLASH_AT,xpg_gg,sa,&gen),"Ghost source bank");
   const uint8_t*trainer=src+XGBA_PC_FLASH_AT+sa[0];player(3,src,trainer);player(7,before,trainer);player(7,candidate,trainer);
   need(xgba_hns_joint_guard(before,candidate,XGBA_PC_SNAPSHOT_BYTES)&&xhj_identity(before,candidate,XGBA_PC_SNAPSHOT_BYTES,trainer)&&matches(g,src,tmp)&&matches(h,before,tmp)&&matches(r,other,tmp),"actual H&S three-party guard or frozen peer refused");
   bool ok=pc_portal_write(h,candidate)&&matches(h,candidate,tmp);
   if(!ok){need(pc_portal_write(h,before)&&matches(h,before,tmp),"unsafe rollback");fail("H&S target stage refused");}
   need(matches(h,candidate,tmp)&&matches(g,src,tmp)&&matches(r,other,tmp),"native target readback refused");
   dump(h,"hns-staged.bin");staged=true;puts("PASS exact native H&S combined three-party and bag stage readback");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!committed&&pc_portal_write(h,before)&&matches(h,before,tmp)&&matches(g,src,tmp)&&matches(r,other,tmp),"unsafe rollback");
   puts("ROLLBACK exact");break;
  }
  if(!strcmp(op,"commit")){
   char hexsha[65];uint8_t next[32];need(staged&&!committed&&scanf("%4095s %64s",arg,hexsha)==2,"commit args");owner_hash(arg,hexsha,next);
   need(matches(h,candidate,tmp)&&matches(g,src,tmp)&&matches(r,other,tmp)&&x3_publish(&lineage,7,1,69,owner_sha,next),"actual owner lineage publication refused");
   memcpy(owner_sha,next,32);XgbaTardisDisarm(&g->device);g->device.tardis_walk_phase=1;
   s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;
   s->pending_source=3;s->pending_dest=7;s->pending_generation=1;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){
    if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){
     need(pc_copy_snapshot(g,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp+XGBA_PC_FLASH_AT,src+XGBA_PC_FLASH_AT,FLASH),"source Flash at native midpoint differs");
     hashes(tmp,fsha,snapsha);need(x3_freeze(&lineage,3,7,1,xpg32(tmp+0x370b8),fsha,snapsha),"actual midpoint lineage refused");
     dump(g,"gg-departure.bin");puts("PASS actual Ghost source frozen at native midpoint");
    }
    warp_frame(s);
   }
   for(unsigned j=0;j<180&&h->device.tardis_inside;j++)hidden_frames(h,0,1);
   hidden_frames(h,0,30);need(!h->device.tardis_inside&&s->active==7&&s->generation==2&&lineage.active==7&&lineage.host==2,"native H&S walkout refused");
   departure=input("gg-departure.bin",XGBA_PC_SNAPSHOT_BYTES);need(matches(g,departure,tmp)&&matches(r,other,tmp),"dormant peer changed through walkout");
   dump(h,"hns-arrival.bin");committed=true;puts("PASS actual native H&S walkout, no reset; untouched dormant peers");continue;
  }
  if(!strcmp(op,"saveack")){
   char hexsha[65];uint8_t next[32];need(committed&&!saved&&scanf("%4095s %64s",arg,hexsha)==2,"save ack args");owner_hash(arg,hexsha,next);
   need(x3_saved(&lineage,7,2,70,owner_sha,next),"actual ordinary Save lineage refused");
   memcpy(owner_sha,next,32);saved=true;puts("PASS actual ordinary H&S Save owner lineage advanced to 71");continue;
  }
  need(!frozen||committed,"frozen source until transaction resolve");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"native key");
  if(!strcmp(op,"step"))hidden_frames(committed?h:g,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(committed?h:g,key,1);hidden_frames(committed?h:g,0,24);}else fail("unknown op");
 }
 free(src);free(before);free(candidate);free(other);free(departure);free(tmp);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
