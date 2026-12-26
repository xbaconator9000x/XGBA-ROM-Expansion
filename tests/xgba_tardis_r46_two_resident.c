/* Actual direct Johto <-> Hoenn resident route with private inputs only. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
static void receipt46(const char*dir,const char*name,const uint8_t*data){char path[256];int n=snprintf(path,sizeof(path),"%s/%s.private.sav",dir,name);need(n>0&&n<(int)sizeof(path)&&private_bytes(path,data,FLASH),"private native receipt failed");}
int main(int argc,char**argv){
 /* hns.gba ee.gba original.sav ee-prewarm hns-out ee-heal-return bridge private-dir */
 if(argc!=9)return 2;mLogSetDefaultLogger(&logger);struct World h={0},e={0};h.rom=input(argv[1],32u<<20);e.rom=input(argv[2],32u<<20);h.flash=input(argv[3],FLASH);e.flash=malloc(FLASH);need(e.flash!=NULL,"blank Hoenn Flash allocation");memset(e.flash,255,FLASH);h.flash_size=e.flash_size=FLASH;
 hashcheck(h.rom,32u<<20,HNS_WALK_ROM);hashcheck(e.rom,32u<<20,R40_EE_ROM);hashcheck(h.flash,FLASH,"bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1");XgbaProviderSha256(h.rom,32u<<20,h.digest);XgbaProviderSha256(e.rom,32u<<20,e.digest);
 mount(&h,7);mount(&e,2);struct mCore*hc=h.core,*ec=e.core;play(&e,argv[4],0,0,0);uint8_t*ee=flash_now(&e);const uint8_t*eb=native_section(ee,1,0x08012025u);need(eb&&rd16(eb)==2&&rd16(eb+2)==17&&eb[4]==0&&eb[5]==9&&rd32(eb+0xffc)==1,"Hoenn first native Save not at phonebox");receipt46(argv[8],"ee-first",ee);
 h.device.tardis_walk_enabled=1;h.device.tardis_walk_phase=0;need(XgbaTardisArm(&h.device,h.digest,1u<<2,1),"H&S arm");play(&h,argv[5],2,1,5);uint8_t*hs=flash_now(&h);need(h.device.tardis_inside,"native H&S board not acknowledged");receipt46(argv[8],"hns-departure",hs);char dir[]="/tmp/xgba-r46-two-XXXXXX";need(mkdtemp(dir)!=NULL,"private stage");r40_dormant(&e,ee);
 uint8_t*to=stage_pair(dir,argv[7],1,"heart-soul","emerald",hs,ee);r40_commit(dir,&e,ee,to,ee_r40_plan);receipt46(argv[8],"ee-projected",to);r40_dormant(&h,hs);need(h.core==hc&&e.core==ec,"core replacement");
 need(XgbaTardisArm(&e.device,e.digest,1u<<7,2),"Hoenn arm");play(&e,argv[6],7,2,r40_generation(to));uint8_t*dep=flash_now(&e);receipt46(argv[8],"ee-departure",dep);r40_dormant(&h,hs);
 uint8_t*home=stage_pair(dir,argv[7],2,"emerald","heart-soul",dep,hs);r40_commit(dir,&h,hs,home,r40_home_plan);receipt46(argv[8],"hns-return",home);h.device.tardis_walk_phase=2;for(unsigned i=0;i<180&&h.device.tardis_inside;i++)hidden_frames(&h,0,1);
 need(!h.device.tardis_inside&&h.core==hc&&e.core==ec,"same resident context/walk-out failed");r40_dormant(&h,home);r40_dormant(&e,dep);puts("PASS direct Johto-Hoenn-Johto same-mounted route, native Save witnesses and canonical transactions. Separate native receipt verification required.");return 0;
}
