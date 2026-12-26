/* Private joined native four-resident route; no active-travel cold reload. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
#include "xgba_tardis_ub_r47_live_adapter.h"
static void receipt47(const char*dir,const char*name,const uint8_t*data){char path[256];int n=snprintf(path,sizeof path,"%s/%s.private.sav",dir,name);need(n>0&&n<(int)sizeof path&&private_bytes(path,data,FLASH),"private native receipt failed");}
/* Ensure the canonical bridge enforces Unbound's native story gate for this route. */
static uint8_t *stage47(const char*dir,const char*bridge,unsigned generation,const char*source,const char*target,const uint8_t*from,const uint8_t*to){char a[256],b[256],out[256],state[256],candidate[256],g[20];snprintf(a,sizeof a,"%s/from",dir);snprintf(b,sizeof b,"%s/to",dir);snprintf(out,sizeof out,"%s/out",dir);snprintf(state,sizeof state,"%s/state",dir);snprintf(candidate,sizeof candidate,"%s/candidate",dir);unlink(a);unlink(b);unlink(out);unlink(candidate);need(private_bytes(a,from,FLASH)&&private_bytes(b,to,FLASH),"private projection files failed");snprintf(g,sizeof g,"%u",generation);pid_t pid=fork();need(pid>=0,"cannot launch bridge");if(!pid){execlp("python3","python3",bridge,state,source,target,g,a,b,out,candidate,"--ub-story-gate",(char*)NULL);_exit(127);}int status;need(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"shared gated bridge refused");return input(out,FLASH);}
int main(int argc,char**argv){
 /* HNS EE UB OD ROMs, HNS and natural OD seeds, EE/UB prewarm,
  * HNS->EE, EE->UB, UB->OD, OD->HNS, bridge, private dir */
 if(argc!=15)return 2;mLogSetDefaultLogger(&logger);
 struct World h={0},e={0},u={0},o={0};
 h.rom=input(argv[1],32u<<20);e.rom=input(argv[2],32u<<20);u.rom=input(argv[3],32u<<20);o.rom=input(argv[4],32u<<20);
 h.flash=input(argv[5],FLASH);o.flash=input(argv[6],FLASH);e.flash=malloc(FLASH);u.flash=malloc(FLASH);need(e.flash&&u.flash,"blank guest Flash allocation");memset(e.flash,255,FLASH);memset(u.flash,255,FLASH);h.flash_size=e.flash_size=u.flash_size=o.flash_size=FLASH;u.gated=true;
 hashcheck(h.rom,32u<<20,HNS_WALK_ROM);hashcheck(e.rom,32u<<20,R40_EE_ROM);hashcheck(u.rom,32u<<20,UB_GATE_ROM);hashcheck(o.rom,32u<<20,OD_NATURAL_WALK_ROM);
 hashcheck(h.flash,FLASH,"bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1");hashcheck(o.flash,FLASH,"6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb");
 XgbaProviderSha256(h.rom,32u<<20,h.digest);XgbaProviderSha256(e.rom,32u<<20,e.digest);XgbaProviderSha256(u.rom,32u<<20,u.digest);XgbaProviderSha256(o.rom,32u<<20,o.digest);
 mount(&h,7);mount(&e,2);mount(&u,4);mount(&o,5);struct mCore*hc=h.core,*ec=e.core,*uc=u.core,*oc=o.core;
 play(&e,argv[7],0,0,0);uint8_t*ee=flash_now(&e);receipt47(argv[14],"ee-first",ee);
 play(&u,argv[8],0,0,0);uint8_t*ub=flash_now(&u);size_t slots[14];unsigned ug;
 need(ub47_bank(ub,slots,&ug)&&ug==1&&ub_field_ready(&u,ub+slots[1]),"native UB first prewarm field unavailable");receipt47(argv[14],"ub-first",ub);
 need(seamless_odyssey(&o),"natural Odyssey prewarm failed");uint8_t*od=flash_now(&o);need(!memcmp(od,o.flash,FLASH),"native Odyssey prewarm changed Flash");receipt47(argv[14],"od-first",od);
 h.device.tardis_walk_enabled=1;h.device.tardis_walk_phase=0;need(XgbaTardisArm(&h.device,h.digest,1u<<2,1),"H&S arm");
 play(&h,argv[9],2,1,5);uint8_t*hs=flash_now(&h);need(h.device.tardis_inside,"H&S board not acknowledged");receipt47(argv[14],"hns-departure",hs);
 char dir[]="/tmp/xgba-r50-four-XXXXXX";need(mkdtemp(dir)!=NULL,"private stage");r40_dormant(&e,ee);r40_dormant(&u,ub);r40_dormant(&o,od);
 uint8_t*et=stage47(dir,argv[13],1,"heart-soul","emerald",hs,ee);r40_commit(dir,&e,ee,et,ee_r40_plan);receipt47(argv[14],"ee-projected",et);r40_dormant(&h,hs);r40_dormant(&u,ub);r40_dormant(&o,od);
 need(XgbaTardisArm(&e.device,e.digest,1u<<4,2),"Hoenn arm");play(&e,argv[10],4,2,r40_generation(et));uint8_t*ed=flash_now(&e);receipt47(argv[14],"ee-departure",ed);r40_dormant(&h,hs);r40_dormant(&u,ub);r40_dormant(&o,od);
 uint8_t*ut=stage47(dir,argv[13],2,"emerald","unbound",ed,ub);r40_commit(dir,&u,ub,ut,ub47_plan);receipt47(argv[14],"ub-projected",ut);r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&o,od);
 need(XgbaTardisArm(&u.device,u.digest,1u<<5,3),"Unbound arm");play(&u,argv[11],5,3,ug);uint8_t*ud=flash_now(&u);receipt47(argv[14],"ub-departure",ud);r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&o,od);
 uint8_t*ot=stage47(dir,argv[13],3,"unbound","odyssey",ud,od);r40_commit(dir,&o,od,ot,od_party_plan);receipt47(argv[14],"od-projected",ot);
 r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&u,ud);
 o.device.tardis_walk_enabled=1;o.device.tardis_walk_phase=0;need(XgbaTardisArm(&o.device,o.digest,1u<<7,4),"Odyssey arm");
 play(&o,argv[12],7,4,r40_generation(ot));uint8_t*dd=flash_now(&o);need(o.device.tardis_inside,"Odyssey boarding not acknowledged");receipt47(argv[14],"od-departure",dd);
 r40_dormant(&h,hs);r40_dormant(&e,ed);r40_dormant(&u,ud);
 uint8_t*home=stage47(dir,argv[13],4,"odyssey","heart-soul",dd,hs);r40_commit(dir,&h,hs,home,r40_home_plan);receipt47(argv[14],"hns-return",home);
 h.device.tardis_walk_phase=2;for(unsigned i=0;i<180&&h.device.tardis_inside;i++)hidden_frames(&h,0,1);
 need(!h.device.tardis_inside&&h.core==hc&&e.core==ec&&u.core==uc&&o.core==oc,"native exit or core replaced");
 r40_dormant(&h,home);r40_dormant(&e,ed);r40_dormant(&u,ud);r40_dormant(&o,dd);
 puts("PASS joined FOUR resident native Johto Hoenn Unbound Odyssey Johto route; independent receipt check required");return 0;
}
