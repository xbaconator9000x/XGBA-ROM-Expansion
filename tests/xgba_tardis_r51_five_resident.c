/* Private joined native five-resident route; no active-travel cold reload. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
#include "xgba_tardis_ub_r47_live_adapter.h"
#include "xgba_tardis_fr_r51_live_adapter.h"
static void receipt47(const char*dir,const char*name,const uint8_t*data){char path[256];int n=snprintf(path,sizeof path,"%s/%s.private.sav",dir,name);need(n>0&&n<(int)sizeof path&&private_bytes(path,data,FLASH),"private native receipt failed");}
/* Ensure the canonical bridge enforces Unbound's native story gate for this route. */
static uint8_t *stage47(const char*dir,const char*bridge,unsigned generation,const char*source,const char*target,const uint8_t*from,const uint8_t*to){char a[256],b[256],out[256],state[256],candidate[256],g[20];snprintf(a,sizeof a,"%s/from",dir);snprintf(b,sizeof b,"%s/to",dir);snprintf(out,sizeof out,"%s/out",dir);snprintf(state,sizeof state,"%s/state",dir);snprintf(candidate,sizeof candidate,"%s/candidate",dir);unlink(a);unlink(b);unlink(out);unlink(candidate);need(private_bytes(a,from,FLASH)&&private_bytes(b,to,FLASH),"private projection files failed");snprintf(g,sizeof g,"%u",generation);pid_t pid=fork();need(pid>=0,"cannot launch bridge");if(!pid){execlp("python3","python3",bridge,state,source,target,g,a,b,out,candidate,"--ub-story-gate",(char*)NULL);_exit(127);}int status;need(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"shared gated bridge refused");return input(out,FLASH);}
static bool fr51_warm(struct World*w){
 struct mCore*c=w->core;const uint8_t*sb1=native_section(w->flash,1,0x08012025u);if(!sb1||rd16(sb1)!=20||rd16(sb1+2)!=14)return false;
 hidden_frames(w,0,1000);if(c->busRead32(c,UB_CB2)!=0x080ec9d5u)return false;
 hidden_frames(w,8,1);hidden_frames(w,0,90);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1,1);hidden_frames(w,0,180);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1,1);hidden_frames(w,0,360);
 if(c->busRead32(c,UB_CB2)!=0x0800c2d5u)return false;
 hidden_frames(w,1,1);hidden_frames(w,0,400);
 unsigned stable=0;for(unsigned i=0;i<360;i++){hidden_frames(w,0,1);if(ub_field_ready(w,sb1)){if(++stable==12)break;}else stable=0;}
 if(stable!=12)return false;uint8_t*raw=flash_now(w);bool exact=!memcmp(raw,w->flash,FLASH);free(raw);return exact;
}
int main(int argc,char**argv){
 /* HNS EE UB OD ROMs, HNS and natural OD seeds, EE/UB prewarm,
  * HNS->EE, EE->UB, UB->OD, OD->HNS, bridge, private dir */
 if(argc!=18)return 2;mLogSetDefaultLogger(&logger);
 struct World h={0},e={0},u={0},o={0},f={0};
 h.rom=input(argv[1],32u<<20);e.rom=input(argv[2],32u<<20);u.rom=input(argv[3],32u<<20);o.rom=input(argv[4],32u<<20);
 f.rom=input(argv[15],16u<<20);f.flash=input(argv[16],FLASH);f.flash_size=FLASH;hashcheck(f.rom,16u<<20,R51_FR_ROM);hashcheck(f.flash,FLASH,"4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116");XgbaProviderSha256(f.rom,16u<<20,f.digest);
 h.flash=input(argv[5],FLASH);o.flash=input(argv[6],FLASH);e.flash=malloc(FLASH);u.flash=malloc(FLASH);need(e.flash&&u.flash,"blank guest Flash allocation");memset(e.flash,255,FLASH);memset(u.flash,255,FLASH);h.flash_size=e.flash_size=u.flash_size=o.flash_size=FLASH;u.gated=true;
 hashcheck(h.rom,32u<<20,HNS_WALK_ROM);hashcheck(e.rom,32u<<20,R40_EE_ROM);hashcheck(u.rom,32u<<20,UB_GATE_ROM);hashcheck(o.rom,32u<<20,OD_NATURAL_WALK_ROM);
 hashcheck(h.flash,FLASH,"bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1");hashcheck(o.flash,FLASH,"6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb");
 XgbaProviderSha256(h.rom,32u<<20,h.digest);XgbaProviderSha256(e.rom,32u<<20,e.digest);XgbaProviderSha256(u.rom,32u<<20,u.digest);XgbaProviderSha256(o.rom,32u<<20,o.digest);
 mount(&h,7);mount(&e,2);mount(&u,4);mount(&o,5);mount(&f,1);struct mCore*fc=f.core;struct mCore*hc=h.core,*ec=e.core,*uc=u.core,*oc=o.core;
 play(&e,argv[7],0,0,0);uint8_t*ee=flash_now(&e);receipt47(argv[14],"ee-first",ee);
 play(&u,argv[8],0,0,0);uint8_t*ub=flash_now(&u);size_t slots[14];unsigned ug;
 need(ub47_bank(ub,slots,&ug)&&ug==1&&ub_field_ready(&u,ub+slots[1]),"native UB first prewarm field unavailable");receipt47(argv[14],"ub-first",ub);
 need(seamless_odyssey(&o),"natural Odyssey prewarm failed");uint8_t*od=flash_now(&o);need(!memcmp(od,o.flash,FLASH),"native Odyssey prewarm changed Flash");receipt47(argv[14],"od-first",od);
 need(fr51_warm(&f),"stock FireRed native prewarm failed");uint8_t*fr=flash_now(&f);receipt47(argv[14],"fr-first",fr);
 h.device.tardis_walk_enabled=1;h.device.tardis_walk_phase=0;need(XgbaTardisArm(&h.device,h.digest,1u<<1,1),"H&S arm");
 play(&h,argv[9],1,1,5);uint8_t*hs=flash_now(&h);need(h.device.tardis_inside,"H&S board not acknowledged");receipt47(argv[14],"hns-departure",hs);
 char dir[]="/tmp/xgba-r50-four-XXXXXX";need(mkdtemp(dir)!=NULL,"private stage");r40_dormant(&e,ee);r40_dormant(&u,ub);r40_dormant(&o,od);
 r40_dormant(&f,fr);uint8_t*ft=stage47(dir,argv[13],1,"heart-soul","firered",hs,fr);r40_commit(dir,&f,fr,ft,fr51_plan);receipt47(argv[14],"fr-projected",ft);
 need(XgbaTardisArm(&f.device,f.digest,1u<<2,2),"Kanto arm");play(&f,argv[17],2,2,r40_generation(ft));uint8_t*fd=flash_now(&f);receipt47(argv[14],"fr-departure",fd);r40_dormant(&h,hs);r40_dormant(&e,ee);r40_dormant(&u,ub);r40_dormant(&o,od);
 uint8_t*et=stage47(dir,argv[13],2,"firered","emerald",fd,ee);r40_commit(dir,&e,ee,et,ee_r40_plan);receipt47(argv[14],"ee-projected",et);r40_dormant(&h,hs);r40_dormant(&u,ub);r40_dormant(&o,od);
 need(XgbaTardisArm(&e.device,e.digest,1u<<4,3),"Hoenn arm");play(&e,argv[10],4,3,r40_generation(et));uint8_t*ed=flash_now(&e);receipt47(argv[14],"ee-departure",ed);r40_dormant(&h,hs);r40_dormant(&u,ub);r40_dormant(&o,od);
 uint8_t*ut=stage47(dir,argv[13],3,"emerald","unbound",ed,ub);r40_commit(dir,&u,ub,ut,ub47_plan);receipt47(argv[14],"ub-projected",ut);r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&o,od);
 need(XgbaTardisArm(&u.device,u.digest,1u<<5,4),"Unbound arm");play(&u,argv[11],5,4,ug);uint8_t*ud=flash_now(&u);receipt47(argv[14],"ub-departure",ud);r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&o,od);
 uint8_t*ot=stage47(dir,argv[13],4,"unbound","odyssey",ud,od);r40_commit(dir,&o,od,ot,od_party_plan);receipt47(argv[14],"od-projected",ot);
 r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&u,ud);
 o.device.tardis_walk_enabled=1;o.device.tardis_walk_phase=0;need(XgbaTardisArm(&o.device,o.digest,1u<<7,5),"Odyssey arm");
 play(&o,argv[12],7,5,r40_generation(ot));uint8_t*dd=flash_now(&o);need(o.device.tardis_inside,"Odyssey boarding not acknowledged");receipt47(argv[14],"od-departure",dd);
 r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&u,ud);
 uint8_t*home=stage47(dir,argv[13],5,"odyssey","heart-soul",dd,hs);r40_commit(dir,&h,hs,home,r40_home_plan);receipt47(argv[14],"hns-return",home);
 h.device.tardis_walk_phase=2;for(unsigned i=0;i<180&&h.device.tardis_inside;i++)hidden_frames(&h,0,1);
 need(!h.device.tardis_inside&&h.core==hc&&e.core==ec&&u.core==uc&&o.core==oc&&f.core==fc,"native exit or core replaced");
 r40_dormant(&h,home);r40_dormant(&e,ed);r40_dormant(&u,ud);r40_dormant(&o,dd);r40_dormant(&f,fd);
 puts("PASS joined FIVE resident native Johto Kanto Hoenn Unbound Odyssey Johto route; independent receipt check required");return 0;
}
