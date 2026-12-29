/* R132 scoped H&S→RR real native return with per-world departure lineage.
 * GG mounted but explicitly excluded from route authorization. */
#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
#include "../integration/mgba/xgba_hns_joint_guard.h"
static void dump(struct World*w,const char*name){
 uint8_t*p=malloc(XGBA_PC_SNAPSHOT_BYTES);need(p&&pc_copy_snapshot(w,p,XGBA_PC_SNAPSHOT_BYTES),"native snapshot");
 need(private_bytes(name,p,XGBA_PC_SNAPSHOT_BYTES),"snapshot output");free(p);
}
static void pin(const uint8_t*p,size_t n,const char*expected){
 char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact R130 input pin");
}
static int short_oam(struct World*w){
 const size_t d=0x50416c;
 if(rd16(w->rom+d+6)!=512||rd16(w->rom+d+8)!=32||rd16(w->rom+d+10)!=32)return -1;
 uint32_t t=rd32(w->rom+d+28),a=rd32(w->rom+t-0x08000000u);
 if(t!=0x08508e2cu||a<0x08000000u||a>0x0a000000u-512)return -1;
 struct mCore*c=w->core;if(!(c->busRead16(c,0x04000000u)&0x40))return -1;
 int found=-1;
 for(int i=0;i<128;i++){
  uint32_t off=0x07000000u+8*i;unsigned at=c->busRead16(c,off),b=c->busRead16(c,off+2),v=c->busRead16(c,off+4);
  if((at&0x2300)||at>>14||b>>14!=2)continue;
  unsigned tile=v&1023;if(tile>1024-16)continue;
  unsigned j;for(j=0;j<512;j++)if(c->busRead8(c,0x06010000u+tile*32+j)!=w->rom[a-0x08000000u+j])break;
  if(j==512){if(found>=0)return -1;found=i;}
 }
 return found;
}
static void hs_field(struct World*w,bool boarded){
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x030041d8);
 need(sb>=0x02000000&&sb<=0x02040000-0x3d00&&!(sb&3)&&c->busRead16(c,sb+4)==23&&c->busRead16(c,sb+6)==(boarded?13:14)&&
 !c->busRead16(c,sb+8)&&c->busRead32(c,0x03005bd8)==0x081974ed&&c->busRead32(c,0x03005bdc)==0x0819a0a1&&
 !!w->device.tardis_inside==boarded&&short_oam(w)>=0,"exact prepared H&S short-art field anchor refused");
 uint8_t oam[1024],vram[32768];for(unsigned i=0;i<sizeof oam;i++)oam[i]=c->busRead8(c,0x07000000u+i);
 for(unsigned i=0;i<sizeof vram;i++)vram[i]=c->busRead8(c,0x06010000u+i);
 need(private_bytes(boarded?"hns-boarded.oam":"hns-cold.oam",oam,sizeof oam)&&private_bytes(boarded?"hns-boarded.vram":"hns-cold.vram",vram,sizeof vram),"native OAM evidence");
 printf("H&S native short OAM=%d boarded=%u\n",short_oam(w),boarded);
}
#include "../integration/mgba/xgba_three_departure_guard.h"
static void hashes(const uint8_t*raw,uint8_t*f,uint8_t*s){XgbaProviderSha256(raw+XGBA_PC_FLASH_AT,FLASH,f);XgbaProviderSha256(raw,XGBA_PC_SNAPSHOT_BYTES,s);}
static void owner_hash(const char*path,const char*expected,uint8_t*out){
 FILE*f=fopen(path,"rb");need(f&&!fseek(f,0,SEEK_END),"owner file");long len=ftell(f);need(len>0&&len<=36*1024*1024&&!fseek(f,0,SEEK_SET),"owner geometry");uint8_t*data=malloc((size_t)len);need(data&&fread(data,1,(size_t)len,f)==(size_t)len&&!fclose(f),"owner read");
 pin(data,(size_t)len,expected);XgbaProviderSha256(data,(size_t)len,out);free(data);
}
static bool matches(struct World*w,const uint8_t*want,uint8_t*tmp){return pc_copy_snapshot(w,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,want,XGBA_PC_SNAPSHOT_BYTES);}
static void rr_trainer(const uint8_t*raw,const uint8_t*trainer){
 unsigned sec[14],sb2;uint32_t gen;
 need(xpg_bank(raw+XGBA_PC_FLASH_AT,xpg_rr,sec,&gen)&&xj_span(xpg32(raw+XGBA_PC_EW+0x500c),14,&sb2)&&
      !memcmp(raw+XGBA_PC_FLASH_AT+sec[0],trainer,14)&&!memcmp(raw+sb2,trainer,14),"RR shared trainer differs");
}
#ifndef XGBA_RETURN_EMBEDDED
int main(int argc,char**argv){
 if(argc!=9)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 uint8_t *rr=input(argv[1],32u<<20),*gg=input(argv[2],32u<<20),*rf=input(argv[3],FLASH),*gf=input(argv[4],FLASH);
 pin(rf,FLASH,"9635cbe628281d8b2064b423edb9c21d1523a7a410cf2faef824568b1e8a8dc2");
 pin(gf,FLASH,"976b5c17d8a46417c2062282fa1c725996283c41ed7a5c2568fbbc5be2c8f8bf");
 char error[512];struct Session*s=(struct Session*)pc_open_mode(rr,32u<<20,gg,32u<<20,rf,FLASH,gf,FLASH,6,error,sizeof error,true);
 free(rr);free(gg);free(rf);free(gf);need(s!=NULL,error);
 struct World*h=s->world+7,*r=s->world+6,*g=s->world+3;
 h->rom=input(argv[5],32u<<20);h->flash=input(argv[6],FLASH);h->flash_size=FLASH;
 pin(h->rom,32u<<20,"b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213");
 pin(h->flash,FLASH,"01fa9cb407cdf89b886835e3d04ca19d72c0e6a306315f8c541f2fec7de5abbf");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 /* Native prewarm of RR, not active transition. GG remains isolated. */
 r->device.tardis_walk_enabled=1;r->device.tardis_walk_phase=1;hidden_frames(r,64,8);hidden_frames(r,0,30);
 for(unsigned j=0;j<6&&!r->device.tardis_inside;j++){hidden_frames(r,1,1);hidden_frames(r,0,120);}
 need(pc_portal_field(r,1,true),"RR dormant cold boarding refused");
 dump(r,"rr-boarded.bin");dump(g,"gg-before.bin");
 uint8_t *before=input("rr-boarded.bin",XGBA_PC_SNAPSHOT_BYTES),*other=input("gg-before.bin",XGBA_PC_SNAPSHOT_BYTES);
 uint8_t owner_sha[32],fsha[32],snapsha[32];owner_hash(argv[7],argv[8],owner_sha);
 struct X3Lineage lineage;need(x3_initial(&lineage,7,1,18,owner_sha),"initial owner lineage");
 hashes(before,fsha,snapsha);need(x3_register_cold(&lineage,6,xpg32(before+0x370b8),fsha,snapsha),"RR exact cold lineage");
 /* Only H&S is the newly recovered active source in this host. */
 s->active=7;s->generation=1;s->configured=(1u<<6)|(1u<<7);h->warmed=h->entered=true;
 XgbaTardisDisarm(&r->device);h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=0;
 need(XgbaTardisArm(&h->device,h->digest,1u<<6,s->generation),"H&S only authorized RR route");
 puts("R132 THREE RESIDENT contexts, active H&S, RR exact cold lineage, GG isolated");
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
   need(x3_validate(&lineage,6,1,18,owner_sha,xpg32(before+0x370b8),fsha,snapsha,&previous)&&!previous,"cold native departure lineage refused");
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
   need(matches(r,candidate,tmp)&&matches(h,src,tmp)&&matches(g,other,tmp)&&x3_publish(&lineage,6,1,18,owner_sha,next),"owner lineage publication refused");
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
   owner_hash(arg,hexsha,next);need(x3_saved(&lineage,6,2,19,owner_sha,next),"ordinary Save owner lineage refused");
   memcpy(owner_sha,next,32);saved=true;puts("PASS actual ordinary RR Save owner lineage advanced to 20");continue;
  }
  if(!strcmp(op,"readmit")){
   struct XgbaTardisRequest q;unsigned previous=0;
   need(saved&&XgbaTardisTake(&r->device,&q)&&q.target==7&&q.generation==2&&!memcmp(q.source_sha256,r->digest,32)&&r->device.tardis_inside&&!XgbaTardisTake(&r->device,&q),"native RR re-admission request absent");
   need(matches(h,departure,tmp)&&matches(g,other,tmp),"exact earlier dormant native peer differs");
   hashes(departure,fsha,snapsha);
   need(x3_validate(&lineage,7,2,20,owner_sha,xpg32(departure+0x1780),fsha,snapsha,&previous)&&previous==6,"same-host prior H&S departure authentication refused");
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

#endif
