/* R133 actual three resident contexts, explicitly sealed player, bounded
 * RR→fresh GG→H&S itinerary and actual prior RR re-admission. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
static unsigned scratch_at(unsigned w){return w==7?0x1780:0x370b8;}
static const unsigned*bank_len(unsigned w){return w==7?xhb_len:w==6?xpg_rr:xpg_gg;}
static void player_field(unsigned w,const uint8_t*raw,const uint8_t*trainer){
 unsigned sec[14],sb2;uint32_t gen;
 need(xpg_bank(raw+XGBA_PC_FLASH_AT,bank_len(w),sec,&gen)&&xj_span(xpg32(raw+XGBA_PC_EW+(w==7?0x41d4:0x500c)),14,&sb2)&&
      !memcmp(raw+XGBA_PC_FLASH_AT+sec[0],trainer,14)&&!memcmp(raw+sb2,trainer,14),"same-player native field differs");
}
static void source_field(struct World*w,unsigned id,unsigned target){
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,id==7?0x030041d8:0x03005008);
 need(w->device.tardis_inside&&sb>=0x02000000u&&sb<=0x02040000u-0x3d68u&&!(sb&3),"native source not boarded");
 if(id==7){
  need(short_oam(w)>=0&&c->busRead16(c,sb+4)==23&&c->busRead16(c,sb+6)==13&&!c->busRead16(c,sb+8)&&
       c->busRead32(c,0x03005bd8)==0x081974ed&&c->busRead32(c,0x03005bdc)==0x0819a0a1,"native H&S short source field differs");
 }else{
  need(native_tardis_oam(w,id)>=0&&c->busRead16(c,sb)==(id==6?20:25)&&c->busRead16(c,sb+2)==13&&c->busRead16(c,sb+4)==3&&
       c->busRead32(c,0x030030f0)==0x08056535&&c->busRead32(c,0x030030f4)==0x080565b5,"native paired source field differs");
 }
 need(c->busRead32(c,0x02000000u+scratch_at(id))==x3_scratch(id,target),"native selected route scratch differs");
}
static void file_dump(struct World*w,const char*prefix,unsigned phase){
 char path[96];snprintf(path,sizeof path,"%s-%u.bin",prefix,phase);dump(w,path);
}
int main(int argc,char**argv){
 if(argc!=9&&argc!=10)return 2;bool full_circuit=argc==10&&!strcmp(argv[9],"--complete-circuit");bool potion=argc==10&&!strcmp(argv[9],"--rr-potion");if(argc==10&&!full_circuit&&!potion)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 uint8_t *rr=input(argv[1],32u<<20),*gg=input(argv[2],32u<<20),*rf=input(argv[3],FLASH),*gf=input(argv[4],FLASH);
 pin(rf,FLASH,potion?"0b765500345713c2b940893c45be110d3b5b26963e757b55fc26fe7e37a95c76":"9dcfc487a23eb25d033d5ef8d869cf86da75d0797120b339849085f44d98c1d3");
 pin(gf,FLASH,potion?"2654aa2b0eec708ac95cea331502535b0af24961bb35c5e179c7f8c08d81a714":"4ac81f8264b4b6e0575fe91d163a311a560dd9f3e1c7b392b1e43ff9a4ccb6cf");
 /* Fresh Ghost genuinely retains cold map-coordinate scratch (25,14).
  * Do not relax production's cold selector gate: this exact new seed
  * and full independently observed cold snapshot are separately pinned. */
 need(!atomic_flag_test_and_set(&api_busy),"diagnostic host busy");
 struct Session*s=calloc(1,sizeof *s);need(s!=NULL,"diagnostic host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 struct World*h=s->world+7,*r=s->world+6,*g=s->world+3;
 r->rom=rr;r->flash=rf;r->flash_size=FLASH;g->rom=gg;g->flash=gf;g->flash_size=FLASH;
 pin(rr,32u<<20,pc_profiles[0].rom);pin(gg,32u<<20,pc_profiles[1].rom);
 for(unsigned id=3;id<=6;id+=3){
  struct World*w=s->world+id;XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,id);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  if(id==6){static const unsigned keys[]={0,8,0,1,0,1,0,1,0,1,0},frames[]={900,15,60,8,140,12,75,10,155,10,395};
   for(unsigned j=0;j<sizeof keys/sizeof *keys;j++)hidden_frames(w,keys[j],frames[j]);
   need(pc_portal_cold_active(w,1),"exact returned RR cold native field refused");
  }else{
   hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);hidden_frames(w,1,1);hidden_frames(w,0,24);hidden_frames(w,0,180);
   for(unsigned j=0;j<8;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
   for(unsigned j=0;j<12;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
   for(unsigned j=0;j<6;j++){hidden_frames(w,2,1);hidden_frames(w,0,24);}hidden_frames(w,0,100);
   uint8_t*raw=malloc(XGBA_PC_SNAPSHOT_BYTES);need(raw&&pc_copy_snapshot(w,raw,XGBA_PC_SNAPSHOT_BYTES),"fresh Ghost cold snapshot");
   pin(raw,XGBA_PC_SNAPSHOT_BYTES,potion?"f1753abcc643cb56bc2840daad2e465a80835e01b8a25fbb430517d10a5f5f3a":"1234b849f00680dbc1ce5909717273e52c93472cab1dfc6302e7c24db12cc628");free(raw);
   w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;hidden_frames(w,64,8);hidden_frames(w,0,30);
   for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
   need(pc_portal_field(w,2,true),"fresh Ghost dormant native board refused");
  }
  w->warmed=true;
 }
 r->device.tardis_walk_enabled=1;s->active=6;s->generation=1;r->entered=true;s->seamless=true;s->inside_warp=true;
 h->rom=input(argv[5],32u<<20);h->flash=input(argv[6],FLASH);h->flash_size=FLASH;
 pin(h->rom,32u<<20,"b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213");
 pin(h->flash,FLASH,potion?"bd5cb8b448323b6a4c577436fc83b6ebb366f729aae483b50231122cf5e564b3":"01fa9cb407cdf89b886835e3d04ca19d72c0e6a306315f8c541f2fec7de5abbf");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=1;hidden_frames(h,64,1);hidden_frames(h,0,20);
 for(unsigned j=0;j<6&&!h->device.tardis_inside;j++){hidden_frames(h,1,1);hidden_frames(h,0,120);}
 hs_field(h,true);h->warmed=h->entered=true;dump(h,"hns-boarded.bin");dump(g,"gg-boarded.bin");dump(r,"rr-cold.bin");
 uint8_t* dormant[8]={0};dormant[3]=input("gg-boarded.bin",XGBA_PC_SNAPSHOT_BYTES);dormant[7]=input("hns-boarded.bin",XGBA_PC_SNAPSHOT_BYTES);
 uint8_t owner_sha[32],fsha[32],snapsha[32];owner_hash(argv[7],argv[8],owner_sha);
 struct X3Lineage lineage;need(x3_initial(&lineage,6,1,potion?40:20,owner_sha),"initial three-world owner lineage");
 for(unsigned id=3;id<=7;id+=4){hashes(dormant[id],fsha,snapsha);need(x3_register_cold(&lineage,id,xpg32(dormant[id]+scratch_at(id)),fsha,snapsha),"exact cold lineage registration");}
 s->configured=(1u<<3)|(1u<<6)|(1u<<7);
 need(XgbaTardisArm(&r->device,r->digest,(1u<<3)|(1u<<7),s->generation),"three-world initial native route arm");
 puts(potion?"R140 THREE SAME-PLAYER resident contexts, Growl-mutated RR active, exact Ghost/H&S cold lineage":"R133 THREE SAME-PLAYER resident contexts, RR active, fresh Ghost and H&S exact cold lineage");
 char op[16],arg[4096];unsigned n,phase=0,active=6,target=potion?7:3,admitted_previous=0;
 bool frozen=false,staged=false,committed=false,saved=false;
 uint8_t *src=NULL,*candidate=NULL,*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp!=NULL,"snapshot allocation");
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(s->world+active,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(s->world+active,tmp,XGBA_PC_SNAPSHOT_BYTES),"LCD snapshot");FILE*f=fopen(arg,"wbx");need(f!=NULL,"LCD path");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"LCD write");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;struct World*w=s->world+active;need(!frozen&&!staged&&!committed&&XgbaTardisTake(&w->device,&req)&&req.target==target&&req.generation==lineage.host&&!memcmp(req.source_sha256,w->digest,32)&&w->device.tardis_inside,"native three-world request refused");
   need(!XgbaTardisTake(&w->device,&req),"duplicate native request");source_field(w,active,target);
   free(src);src=malloc(XGBA_PC_SNAPSHOT_BYTES);need(src&&pc_copy_snapshot(w,src,XGBA_PC_SNAPSHOT_BYTES),"source request snapshot");
   for(unsigned id=3;id<=7;id++)if(dormant[id])need(matches(s->world+id,dormant[id],tmp),"dormant native peer changed");
   unsigned previous=99;hashes(dormant[target],fsha,snapsha);
   need(x3_validate(&lineage,target,lineage.host,lineage.owner,owner_sha,xpg32(dormant[target]+scratch_at(target)),fsha,snapsha,&previous),"same-host lineage admission refused");
   file_dump(w,"source-request",phase);file_dump(s->world+target,"target-frozen",phase);
   unsigned other=active+target==9?7:active+target==10?6:3;file_dump(s->world+other,"other-frozen",phase);
   admitted_previous=previous;
   if(phase==2){need(previous==3,"RR prior departure must be toward Ghost, not current H&S");
    if(!full_circuit){puts("PASS actual H&S native RR request re-admits earlier RR→Ghost departure across three active worlds; no third activation");break;}
    puts("PASS actual H&S native RR request re-admits earlier RR→Ghost departure across three active worlds; awaiting owner plan");frozen=true;continue;
   }
   need(!previous,"expected exact cold target admission");frozen=true;printf("PASS actual route %u→%u, exact cold lineage admission; awaiting owner plan\n",active,target);continue;
  }
  if(!strcmp(op,"stage")){
   need(frozen&&!staged&&!committed&&scanf("%4095s",arg)==1,"stage args");free(candidate);candidate=input(arg,XGBA_PC_SNAPSHOT_BYTES);
   unsigned sa[14];uint32_t gen;need(xpg_bank(src+XGBA_PC_FLASH_AT,bank_len(active),sa,&gen),"source bank");
   const uint8_t*trainer=src+XGBA_PC_FLASH_AT+sa[0];player_field(active,src,trainer);player_field(target,dormant[target],trainer);player_field(target,candidate,trainer);
   need(target==3?xgba_pc_joint_guard_portal(2,dormant[target],candidate,XGBA_PC_SNAPSHOT_BYTES):
        target==6?admitted_previous==3&&xgba_pc_joint_guard_portal_selected(1,dormant[target],candidate,XGBA_PC_SNAPSHOT_BYTES,admitted_previous):
        xgba_hns_joint_guard(dormant[target],candidate,XGBA_PC_SNAPSHOT_BYTES)&&xhj_identity(dormant[target],candidate,XGBA_PC_SNAPSHOT_BYTES,trainer),"combined target projection guard refused");
   need(matches(s->world+active,src,tmp),"source changed before stage");
   for(unsigned id=3;id<=7;id++)if(dormant[id])need(matches(s->world+id,dormant[id],tmp),"dormant peer changed before stage");
   if(memcmp(dormant[target],candidate,XGBA_PC_SNAPSHOT_BYTES)){
    bool ok=pc_portal_write(s->world+target,candidate)&&matches(s->world+target,candidate,tmp);
    if(!ok){need(pc_portal_write(s->world+target,dormant[target])&&matches(s->world+target,dormant[target],tmp),"unsafe rollback");fail("target stage refused");}
   }
   need(matches(s->world+target,candidate,tmp),"target readback differs");
   file_dump(s->world+target,"target-staged",phase);staged=true;puts("PASS native combined stage readback; awaiting durable publication");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!committed&&pc_portal_write(s->world+target,dormant[target])&&matches(s->world+target,dormant[target],tmp)&&matches(s->world+active,src,tmp),"unsafe rollback");
   puts("ROLLBACK exact");break;
  }
  if(!strcmp(op,"commit")){
   char hexsha[65];uint8_t next[32];need(staged&&!committed&&scanf("%4095s %64s",arg,hexsha)==2,"commit args");owner_hash(arg,hexsha,next);
   need(matches(s->world+target,candidate,tmp)&&matches(s->world+active,src,tmp),"commit peer readback differs");
   for(unsigned id=3;id<=7;id++)if(id!=target&&dormant[id])need(matches(s->world+id,dormant[id],tmp),"other dormant peer changed");
   need(x3_publish(&lineage,target,lineage.host,lineage.owner,owner_sha,next),"actual owner lineage publication refused");memcpy(owner_sha,next,32);
   XgbaTardisDisarm(&s->world[active].device);s->world[active].device.tardis_walk_phase=1;
   s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;
   s->pending_source=active;s->pending_dest=target;s->pending_generation=s->generation;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){
    if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){
     need(pc_copy_snapshot(s->world+active,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp+XGBA_PC_FLASH_AT,src+XGBA_PC_FLASH_AT,FLASH),"source Flash changed at actual midpoint");
     hashes(tmp,fsha,snapsha);need(x3_freeze(&lineage,active,target,lineage.host,xpg32(tmp+scratch_at(active)),fsha,snapsha),"actual midpoint per-world departure refused");
     dormant[active]=malloc(XGBA_PC_SNAPSHOT_BYTES);need(dormant[active]!=NULL,"departure allocation");memcpy(dormant[active],tmp,XGBA_PC_SNAPSHOT_BYTES);
     file_dump(s->world+active,"source-departure",phase);free(dormant[target]);dormant[target]=NULL;puts("PASS actual per-world midpoint departure frozen");
    }
    warp_frame(s);
   }
   for(unsigned j=0;j<180&&s->world[target].device.tardis_inside;j++)hidden_frames(s->world+target,0,1);
   hidden_frames(s->world+target,0,30);need(!s->world[target].device.tardis_inside&&s->active==target&&s->generation==lineage.host,"actual native walkout refused");
   for(unsigned id=3;id<=7;id++)if(dormant[id])need(matches(s->world+id,dormant[id],tmp),"dormant peer changed through walkout");
   active=target;committed=true;file_dump(s->world+active,"arrival",phase);printf("PASS actual same resident route %u active, native walkout no reset\n",active);continue;
  }
  if(!strcmp(op,"saveack")){
   char hexsha[65];uint8_t next[32];need(committed&&!saved&&scanf("%4095s %64s",arg,hexsha)==2,"save ack args");owner_hash(arg,hexsha,next);
   need(x3_saved(&lineage,active,lineage.host,lineage.owner,owner_sha,next),"actual ordinary Save lineage refused");
   memcpy(owner_sha,next,32);saved=true;puts("PASS ordinary native Save owner lineage advanced");continue;
  }
  if(!strcmp(op,"armnext")){
   need(!potion&&saved&&committed&&phase<2,"next route not authorized");
   phase++;target=phase==1?7:6;frozen=staged=committed=saved=false;
   need(XgbaTardisArm(&s->world[active].device,s->world[active].digest,(1u<<6)|(phase==1?(1u<<7):(1u<<3)),lineage.host),"next native route arm");
   s->world[active].device.tardis_walk_enabled=1;s->world[active].device.tardis_walk_phase=0;continue;
  }
  need(!frozen||committed,"source frozen until transaction resolved");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(s->world+active,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(s->world+active,key,1);hidden_frames(s->world+active,0,24);}else fail("unknown op");
 }
 free(src);free(candidate);free(tmp);for(unsigned i=0;i<8;i++)free(dormant[i]);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
