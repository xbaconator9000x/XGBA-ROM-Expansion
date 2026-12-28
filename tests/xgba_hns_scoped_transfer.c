/* R131 isolated RR→H&S same-player native stage/commit diagnostic.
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
int main(int argc,char**argv){
 if(argc!=7)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 uint8_t *rr=input(argv[1],32u<<20),*gg=input(argv[2],32u<<20),*rf=input(argv[3],FLASH),*gf=input(argv[4],FLASH);
 pin(rf,FLASH,"9635cbe628281d8b2064b423edb9c21d1523a7a410cf2faef824568b1e8a8dc2");
 pin(gf,FLASH,"976b5c17d8a46417c2062282fa1c725996283c41ed7a5c2568fbbc5be2c8f8bf");
 char error[512];struct Session*s=(struct Session*)pc_open_mode(rr,32u<<20,gg,32u<<20,rf,FLASH,gf,FLASH,6,error,sizeof error,true);
 free(rr);free(gg);free(rf);free(gf);need(s!=NULL,error);
 struct World*h=s->world+7,*r=s->world+6,*g=s->world+3;
 h->rom=input(argv[5],32u<<20);h->flash=input(argv[6],FLASH);h->flash_size=FLASH;
 pin(h->rom,32u<<20,"b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213");
 pin(h->flash,FLASH,"a3d94255df2639cc75e52dc006c4182883d0c5fd9bf8b825b25154ff87bfe1ba");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=1;hidden_frames(h,64,1);hidden_frames(h,0,20);
 for(unsigned j=0;j<6&&!h->device.tardis_inside;j++){hidden_frames(h,1,1);hidden_frames(h,0,120);}
 hs_field(h,true);dump(h,"hns-boarded.bin");dump(g,"gg-before.bin");dump(r,"rr-before.bin");
 s->configured|=1u<<7;h->warmed=true;
 need(XgbaTardisArm(&r->device,r->digest,1u<<7,s->generation),"exact diagnostic source arm");
 printf("THREE CORES resident source=%u ready=0x%x generation=%"PRIu64" independently pinned; no canonical destination publication\n",s->active,1u<<7,s->generation);
 char op[16],arg[4096];unsigned n;bool frozen=false,staged=false,committed=false;uint8_t *src=NULL,*before=NULL,*candidate=NULL,*other=NULL;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(committed?h:r,arg);continue;}
  if(!strcmp(op,"shot")){uint8_t*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp&&pc_copy_snapshot(committed?h:r,tmp,XGBA_PC_SNAPSHOT_BYTES),"RR snapshot");FILE*f=fopen("rr-shot.ppm","wb");need(f!=NULL,"shot");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"shot");free(tmp);continue;}
  if(!strcmp(op,"request")){need(!frozen&&!staged&&!committed,"one-use request");struct XgbaTardisRequest req;need(XgbaTardisTake(&r->device,&req)&&req.target==7&&req.generation==s->generation&&!memcmp(req.source_sha256,r->digest,32)&&r->device.tardis_inside,"RR native H&S request refused");
   need(!XgbaTardisTake(&r->device,&req),"duplicate guest request");
   dump(r,"rr-request.bin");dump(g,"gg-frozen.bin");dump(h,"hns-frozen.bin");
   puts("PASS native RR -> H&S scoped request, GG isolated, frozen; awaiting private owner plan");
   src=input("rr-request.bin",XGBA_PC_SNAPSHOT_BYTES);before=input("hns-frozen.bin",XGBA_PC_SNAPSHOT_BYTES);other=input("gg-frozen.bin",XGBA_PC_SNAPSHOT_BYTES);
   frozen=true;continue;}
  if(!strcmp(op,"stage")){
   need(frozen&&!staged&&!committed&&scanf("%4095s",arg)==1,"stage args");
   candidate=input(arg,XGBA_PC_SNAPSHOT_BYTES);uint8_t*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp!=NULL,"stage scratch");
   unsigned sa[14];uint32_t gen;
   need(xpg_bank(src+XGBA_PC_FLASH_AT,xpg_rr,sa,&gen),"source native bank");
   const uint8_t*trainer=src+XGBA_PC_FLASH_AT+sa[0];
   uint32_t sb2=r->core->busRead32(r->core,0x0300500cu);
   need(sb2>=0x02000000u&&sb2<=0x0203fff2u&&!memcmp(src+sb2-0x02000000u,trainer,14),"source live trainer differs");
   need(xgba_hns_joint_guard(before,candidate,XGBA_PC_SNAPSHOT_BYTES)&&xhj_identity(before,candidate,XGBA_PC_SNAPSHOT_BYTES,trainer),"combined guard or trainer refused");
   need(pc_copy_snapshot(r,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,src,XGBA_PC_SNAPSHOT_BYTES)&&
        pc_copy_snapshot(g,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,other,XGBA_PC_SNAPSHOT_BYTES)&&
        pc_copy_snapshot(h,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,before,XGBA_PC_SNAPSHOT_BYTES),"frozen peers changed");
   bool ok=pc_portal_write(h,candidate)&&pc_copy_snapshot(h,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,candidate,XGBA_PC_SNAPSHOT_BYTES);
   if(!ok){need(pc_portal_write(h,before)&&pc_copy_snapshot(h,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,before,XGBA_PC_SNAPSHOT_BYTES),"unsafe rollback");fail("target stage refused");}
   dump(h,"hns-staged.bin");free(tmp);staged=true;puts("PASS native combined destination stage readback; awaiting durable owner publication");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!committed&&pc_portal_write(h,before),"rollback refused");dump(h,"hns-rollback.bin");puts("ROLLBACK staged diagnostic target restored");break;
  }
  if(!strcmp(op,"commit")){
   char owner_sha[65];need(staged&&!committed&&scanf("%4095s %64s",arg,owner_sha)==2,"commit args");
   FILE*f=fopen(arg,"rb");need(f&&!fseek(f,0,SEEK_END),"owner file");long len=ftell(f);need(len>0&&len<=36*1024*1024&&!fseek(f,0,SEEK_SET),"owner geometry");uint8_t*data=malloc((size_t)len);need(data&&fread(data,1,(size_t)len,f)==(size_t)len&&!fclose(f),"owner read");pin(data,(size_t)len,owner_sha);free(data);
   uint8_t*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp&&pc_copy_snapshot(h,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,candidate,XGBA_PC_SNAPSHOT_BYTES)&&
        pc_copy_snapshot(r,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,src,XGBA_PC_SNAPSHOT_BYTES)&&
        pc_copy_snapshot(g,tmp,XGBA_PC_SNAPSHOT_BYTES)&&!memcmp(tmp,other,XGBA_PC_SNAPSHOT_BYTES),"commit peer readback differs");free(tmp);
   /* Same existing cores; no new mount/reset. Use released frames through
    * black midpoint and native target exit. No art substitution. */
   XgbaTardisDisarm(&r->device);r->device.tardis_walk_phase=1;
   s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;
   s->pending_source=6;s->pending_dest=7;s->pending_generation=s->generation;
   s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames)warp_frame(s);
   for(unsigned j=0;j<180&&h->device.tardis_inside;j++)hidden_frames(h,0,1);
   hidden_frames(h,0,30);need(!h->device.tardis_inside&&s->active==7&&s->generation==2,"native H&S walkout refused");
   dump(h,"hns-arrival.bin");dump(g,"gg-after.bin");dump(r,"rr-after.bin");
   committed=true;puts("PASS same resident H&S context, native walkout, no boot/reset; scoped owner active");continue;
  }
  need(!frozen||committed,"source frozen until transaction resolved");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(committed?h:r,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(committed?h:r,key,1);hidden_frames(committed?h:r,0,24);}else fail("unknown op");
 }
 free(src);free(before);free(candidate);free(other);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
