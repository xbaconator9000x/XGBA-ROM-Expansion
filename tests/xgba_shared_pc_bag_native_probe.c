/* Owner-private actual mounted two-core PC + party + bag apply/rollback proof.
 * No native request simulation, common coordinator changes or gameplay replay. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
#define SNAP_HEAD 84u
#define RAM_LEN 0x40000u
static uint8_t *snapshot(struct World*w){
 struct mCore*c=w->core;uint8_t*p=malloc(SNAP_HEAD+RAM_LEN);need(p!=NULL,"snapshot allocation");
 memcpy(p,"XGBS",4);memcpy(p+4,w->digest,32);uint8_t*v=flash_now(w);XgbaProviderSha256(v,FLASH,p+36);free(v);
 for(unsigned i=0;i<4;i++)put32le(p+68+4*i,c->busRead32(c,i==0?0x03005008u:i==1?0x0300500cu:i==2?0x030030f0u:0x030030f4u));
 for(unsigned i=0;i<RAM_LEN;i++)p[SNAP_HEAD+i]=c->busRead8(c,0x02000000u+i);return p;
}
static void snapfile(struct World*w,const char*path){uint8_t*p=snapshot(w);need(private_bytes(path,p,SNAP_HEAD+RAM_LEN),"snapshot file");free(p);}
static bool within(uint32_t a,uint32_t b,uint32_t n){return a>=b&&a-b<n;}
static bool allowed(unsigned route,uint32_t a,uint32_t sb1,bool pair){(void)pair;if(route==3)return within(a,sb1+0x430u,13u*4);return route==6&&(within(a,0x0203bb20u,450u*4)||within(a,0x0203c354u,50u*4));}
#define PCS 33744u
static bool joint_allowed(unsigned route,uint32_t a,uint32_t sb1,uint32_t pc){
 if(within(a,sb1+0x34u,604u)||within(a,0x02024284u,600u)||a==0x02024029u||within(a,pc,PCS))return true;
 return allowed(route,a,sb1,false);
}
static bool joint_trial(struct World*w,unsigned route,const uint8_t*p,unsigned n,const uint8_t*old,const uint8_t*next,const uint8_t*expect){
 struct mCore*c=w->core;uint8_t*actual=snapshot(w);bool valid=!memcmp(actual,expect,SNAP_HEAD+RAM_LEN);free(actual);if(!valid)return false;
 uint8_t h[32];XgbaProviderSha256(old,FLASH,h);if(memcmp(h,p+4,32))return false;XgbaProviderSha256(next,FLASH,h);if(memcmp(h,p+36,32))return false;XgbaProviderSha256(expect,SNAP_HEAD+RAM_LEN,h);if(memcmp(h,p+68,32))return false;
 uint32_t sb1=rd32(expect+68),pc=c->busRead32(c,0x03005010u);if((pc&3u)||pc<0x02000000u||pc>0x02040000u-PCS)return false;
 if(pc<sb1+604u+0x34u&&sb1+0x34u<pc+PCS)return false;
 for(unsigned i=0;i<n;i++){const uint8_t*r=p+104+8*i;uint32_t a=rd32(r);if(!joint_allowed(route,a,sb1,pc)||r[4]==r[5]||r[6]||r[7]||c->busRead8(c,a)!=r[4])return false;for(unsigned j=0;j<i;j++)if(a==rd32(p+104+8*j))return false;}
 return true;
}
struct JointNative{struct World*w;unsigned route,n;uint8_t *plan,*expect,*next,*after;};
static bool joint_readback(struct JointNative*x,bool after){uint8_t*v=snapshot(x->w);bool ok=!memcmp(v,after?x->after:x->expect,SNAP_HEAD+RAM_LEN);free(v);return ok;}
static bool joint_apply_native(struct JointNative*x,bool partial){
 struct mCore*c=x->w->core;if(!c->savedataRestore(c,x->next,FLASH,true))return false;
 for(unsigned i=0;i<x->n;i++){const uint8_t*r=x->plan+104+8*i;c->busWrite8(c,rd32(r),r[5]);if(partial&&i==0)return false;}
 return joint_readback(x,true);
}
static bool joint_restore_native(struct JointNative*x){
 struct mCore*c=x->w->core;if(!c->savedataRestore(c,x->w->flash,FLASH,true))return false;
 for(unsigned i=0;i<x->n;i++){const uint8_t*r=x->plan+104+8*i;uint8_t cur=c->busRead8(c,rd32(r));if(cur!=r[4]&&cur!=r[5])return false;if(cur!=r[4])c->busWrite8(c,rd32(r),r[4]);}
 return joint_readback(x,false);
}
static void load_joint(struct JointNative*x,struct World*w,unsigned route,const char*pp,const char*sp,const char*np,unsigned n){
 need(n<=1600,"joint plan cap");x->w=w;x->route=route;x->n=n;x->plan=input(pp,104+8*n);x->expect=input(sp,SNAP_HEAD+RAM_LEN);x->next=input(np,FLASH);need(!memcmp(x->plan,"XGBP",4)&&rd32(x->plan+100)==n,"joint plan format");
 need(joint_trial(w,route,x->plan,n,w->flash,x->next,x->expect),"joint native preflight");x->after=malloc(SNAP_HEAD+RAM_LEN);need(x->after!=NULL,"joint after alloc");memcpy(x->after,x->expect,SNAP_HEAD+RAM_LEN);XgbaProviderSha256(x->next,FLASH,x->after+36);for(unsigned i=0;i<n;i++){const uint8_t*r=x->plan+104+8*i;x->after[SNAP_HEAD+rd32(r)-0x02000000u]=r[5];}
}
static void boot_rr(struct World*w){hidden_frames(w,0,900);hidden_frames(w,8,15);hidden_frames(w,0,60);hidden_frames(w,1,8);hidden_frames(w,0,140);hidden_frames(w,1,12);hidden_frames(w,0,75);hidden_frames(w,1,10);hidden_frames(w,0,155);hidden_frames(w,1,10);hidden_frames(w,0,395);}
static void boot_gg(struct World*w){hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);for(unsigned j=0;j<1;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,180);for(unsigned j=0;j<8;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);for(unsigned j=0;j<12;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);for(unsigned j=0;j<6;j++){hidden_frames(w,2,1);hidden_frames(w,0,24);}hidden_frames(w,0,100);}
int main(int argc,char**argv){
 if(argc!=5&&argc!=6)return 2;bool reverse=argc==6&&!strcmp(argv[5],"reverse");if(argc==6&&!reverse)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);struct World rr={0},gg={0};rr.rom=input(argv[1],32u<<20);rr.flash=input(argv[2],FLASH);gg.rom=input(argv[3],32u<<20);gg.flash=input(argv[4],FLASH);
 hashcheck(rr.rom,32u<<20,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");hashcheck(gg.rom,32u<<20,"3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4");hashcheck(rr.flash,FLASH,reverse?"813659e6a9aa3986ba5c8066a1245b65d896ebc87a88f90c689bfb73e4317108":"2299b993497878734f3ff295be0fbbf446ddc27504116227a032bd3b2845d45f");hashcheck(gg.flash,FLASH,reverse?"2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7":"135effa77fb0a76c6490e62f520439961b5dca8715252c743087e4cc6c596543");
 rr.flash_size=gg.flash_size=FLASH;XgbaProviderSha256(rr.rom,32u<<20,rr.digest);XgbaProviderSha256(gg.rom,32u<<20,gg.digest);mount(&rr,6);mount(&gg,3);rr.core->rtc.override=gg.core->rtc.override=RTC_FIXED;rr.core->rtc.value=gg.core->rtc.value=1797991200000LL;boot_rr(&rr);boot_gg(&gg);
 snapfile(&rr,"rr-before.bin");snapfile(&gg,"gg-before.bin");printf("NATIVE SNAPSHOT RR PC=%08x GG PC=%08x\n",rr.core->busRead32(rr.core,0x03005010u),gg.core->busRead32(gg.core,0x03005010u));
 char rp[4096],rs[4096],rn[4096],gp[4096],gs[4096],gn[4096],ledger[4096],ledger_sha[65];unsigned nr,ng;
 need(scanf("%4095s %4095s %4095s %u %4095s %4095s %4095s %u %4095s %64s",rp,rs,rn,&nr,gp,gs,gn,&ng,ledger,ledger_sha)==10,"joint candidate inputs");struct JointNative a={0},b={0};load_joint(&a,&rr,6,rp,rs,rn,nr);load_joint(&b,&gg,3,gp,gs,gn,ng);
 need(nr&&ng,"both worlds must have actual writes");struct JointNative*src=reverse?&b:&a,*dst=reverse?&a:&b;struct mCore*dc=dst->w->core;uint32_t at=rd32(dst->plan+104);uint8_t old=dc->busRead8(dc,at);dc->busWrite8(dc,at,old^1);need(!joint_trial(dst->w,dst->route,dst->plan,dst->n,dst->w->flash,dst->next,dst->expect),"stale alias accepted");dc->busWrite8(dc,at,old);need(joint_readback(&a,false)&&joint_readback(&b,false),"stale refusal altered peer");puts("PASS JOINT STALE TARGET REJECTED BEFORE SOURCE WRITE");
 need(joint_apply_native(src,false)&&!joint_apply_native(dst,true),"expected native partial target failure");need(joint_restore_native(dst)&&joint_restore_native(src),"native joint rollback failed");need(access("joint-published.json",F_OK)!=0,"ledger published during rollback");puts("PASS JOINT PARTIAL TARGET FAILURE RESTORED BOTH FULL NATIVE SNAPSHOTS");
 FILE*f=fopen(ledger,"rb");need(f!=NULL&&!fseek(f,0,SEEK_END),"candidate ledger read");long l=ftell(f);need(l>0&&l<1000000&&!fseek(f,0,SEEK_SET),"candidate ledger length");uint8_t*doc=malloc(l);need(doc&&fread(doc,1,l,f)==(size_t)l&&!fclose(f),"candidate ledger bytes");hashcheck(doc,l,ledger_sha);
 need(!mkdir("joint-blocked",0700)&&private_bytes("joint-blocked.tmp",doc,l),"publication failure fixture");
 need(joint_apply_native(src,false)&&joint_apply_native(dst,false),"publication fixture native apply");need(rename("joint-blocked.tmp","joint-blocked")!=0,"expected atomic publication refusal");need(joint_restore_native(dst)&&joint_restore_native(src)&&!unlink("joint-blocked.tmp")&&!rmdir("joint-blocked"),"publication refusal rollback");need(access("joint-published.json",F_OK)!=0,"ledger published after refusal");puts("PASS JOINT PUBLICATION REFUSAL RESTORED BOTH FULL NATIVE SNAPSHOTS");
 bool applied=joint_apply_native(src,false)&&joint_apply_native(dst,false);if(!applied){need(joint_restore_native(dst)&&joint_restore_native(src),"joint final apply rollback");fail("joint native apply/readback refused");}
 snapfile(&rr,"rr-after.bin");snapfile(&gg,"gg-after.bin");
 if(!private_bytes("joint-candidate.tmp",doc,l)||rename("joint-candidate.tmp","joint-published.json")){need(joint_restore_native(dst)&&joint_restore_native(src),"joint publication rollback");fail("joint publication failed");}free(doc);need(joint_readback(&a,true)&&joint_readback(&b,true),"joint publication native drift");printf("PASS JOINT NATIVE TWO PEER APPLY AND ONE PUBLICATION RR=%u GG=%u\n",nr,ng);
 /* Runtime remains stopped; preserve original images, and exact proof of
  * rollback to both before states as independent volatile diagnostic. */
 for(unsigned i=0;i<2;i++){struct JointNative*x=i?&b:&a;free(x->plan);free(x->expect);free(x->next);free(x->after);}rr.core->deinit(rr.core);gg.core->deinit(gg.core);free(rr.lcd);free(gg.lcd);free(rr.flash);free(gg.flash);free(rr.rom);free(gg.rom);return 0;
}
