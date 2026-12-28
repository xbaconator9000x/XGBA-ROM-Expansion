/* R130 exact private three-core portal observation; no destination writes,
 * owner publication or activation. Old pair production guard unchanged. */
#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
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
 pin(h->flash,FLASH,"3e0d45d056232c1714a930b2b33b3113eabd4a87c67bccd8813dda17210221bd");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 hidden_frames(h,0,1200);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);
 hs_field(h,false);dump(h,"hns-cold.bin");
 h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=1;hidden_frames(h,64,1);hidden_frames(h,0,20);
 for(unsigned j=0;j<6&&!h->device.tardis_inside;j++){hidden_frames(h,1,1);hidden_frames(h,0,120);}
 hs_field(h,true);dump(h,"hns-boarded.bin");dump(g,"gg-before.bin");dump(r,"rr-before.bin");
 s->configured|=1u<<7;h->warmed=true;
 need(XgbaTardisArm(&r->device,r->digest,(1u<<3)|(1u<<7),s->generation),"exact diagnostic source arm");
 printf("THREE CORES resident source=%u ready=0x%x generation=%"PRIu64" independently pinned; no canonical destination publication\n",s->active,(1u<<3)|(1u<<7),s->generation);
 char op[16],arg[64];unsigned n;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"shot")){uint8_t*tmp=malloc(XGBA_PC_SNAPSHOT_BYTES);need(tmp&&pc_copy_snapshot(r,tmp,XGBA_PC_SNAPSHOT_BYTES),"RR snapshot");FILE*f=fopen("rr-shot.ppm","wb");need(f!=NULL,"shot");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"shot");free(tmp);continue;}
  if(!strcmp(op,"request")){struct XgbaTardisRequest req;need(XgbaTardisTake(&r->device,&req)&&req.target==7&&req.generation==s->generation&&!memcmp(req.source_sha256,r->digest,32)&&r->device.tardis_inside,"RR native H&S request refused");
   need(!XgbaTardisTake(&r->device,&req),"duplicate guest request");
   dump(r,"rr-request.bin");dump(g,"gg-frozen.bin");dump(h,"hns-frozen.bin");
   puts("PASS actual native RR -> H&S request with three mounted cores; frozen, no destination writes or activation");break;}
  need(scanf("%63s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(r,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(r,key,1);hidden_frames(r,0,24);}else fail("unknown op");
 }
 xgba_visual_close((struct XgbaVisual*)s);return 0;
}
