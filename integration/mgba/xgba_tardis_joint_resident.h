#ifndef XGBA_TARDIS_JOINT_RESIDENT_H
#define XGBA_TARDIS_JOINT_RESIDENT_H
/* Production opt-in paired party/PC/bag commit. Both peers are blocked inside
 * actual native portals. Validate complete Flash/EWRAM and PC aliases before
 * any writes, and again after both writes. One durable canonical publication. */
#define JOINT_PC_SIZE 33744u
static bool joint_flash_bounds(unsigned route,const uint8_t*old,const uint8_t*next,bool source,bool first_visit){
 if(route!=3&&route!=6)return false;
 size_t a[14],b[14];unsigned g=0,q=0;
 if(route==6){
  if(!od_live_bank(old,a,&g)||!od_live_bank(next,b,&q)||g!=q||memcmp(a,b,sizeof a))return false;
 }else{
  for(unsigned i=0;i<14;i++){const uint8_t*u=native_section(old,i,0x08012025u),*v=native_section(next,i,0x08012025u);if(!u||!v||u-old!=v-next||rd32(u+0xffc)!=rd32(v+0xffc))return false;a[i]=u-old;}
 }
 if((rd32(old+a[1]+0x34)<1&&(source||!first_visit))||rd32(old+a[1]+0x34)>6||rd32(next+a[1]+0x34)<1||rd32(next+a[1]+0x34)>6)return false;
 size_t p=a[1],pcend=4+(route==6?58*30:80*420),pcwidth=route==6?4080:3968;
 size_t lo[5]={0},hi[5]={0},ext[5]={0},off=0;
 if(route==6){const unsigned ids[]={0,4,13},start[]={0xf24,0xd98,0x450};
  for(unsigned j=0;j<3;j++){lo[j]=a[ids[j]]+start[j];hi[j]=a[ids[j]]+0xff0;ext[j]=off;off+=hi[j]-lo[j];}
  for(unsigned j=3;j<5;j++){lo[j]=(30+j-3)*4096;hi[j]=lo[j]+0xff0;ext[j]=off;off+=0xff0;}
  if(off!=0x2ea4)return false;
 }
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool ok=(i>=p+0xff6&&i<p+0xff8)||(!source&&i>=p+0x34&&i<p+0x38+600);
  for(unsigned k=5;k<14;k++){size_t start=(k-5)*pcwidth,len=pcend>start?pcend-start:0;if(len>pcwidth)len=pcwidth;
   size_t low=start<4?4-start:0;if(len>low)ok|=(i>=a[k]+low&&i<a[k]+len)||(i>=a[k]+0xff6&&i<a[k]+0xff8);
  }
  if(!source&&route==3)ok|=i>=p+0x430&&i<p+0x430+13*4;
  if(!source&&route==6)for(unsigned j=0;j<5;j++)if(i>=lo[j]&&i<hi[j]){size_t k=ext[j]+i-lo[j];ok|=(k>=0x9ac&&k<0x9ac+450*4)||(k>=0x11e0&&k<0x11e0+50*4);}
  if(!ok)return false;
 }
 return true;
}
static bool joint_address(unsigned route,uint32_t addr,uint32_t sb,uint32_t pc,bool source){
 if(in_span(addr,pc+4,route==6?58*30:80*420))return true;
 if(source)return false; /* source keeps exact party and regional bag, clears only moved boxes */
 if(in_span(addr,sb+0x34,604)||in_span(addr,0x02024284u,600)||addr==0x02024029u)return true;
 return route==3?in_span(addr,sb+0x430u,13*4):route==6&&(in_span(addr,0x0203bb20u,450*4)||in_span(addr,0x0203c354u,50*4));
}
struct JointPeer{struct World*w;const uint8_t*old,*next,*expect;uint8_t*after;uint32_t pc;uint8_t rtc[16];int rtc_len;struct LivePlan plan;};
static bool joint_plan(struct JointPeer*p,struct World*w,unsigned route,const uint8_t*old,const uint8_t*next,const uint8_t*expect,const char*path,uint32_t pc,bool source,bool first_visit,bool held){
 struct stat st;
 char hash[65];hex(w->digest,hash);
 if((route==3?strcmp(hash,JOINT_GG_ROM):route==6?(held?strcmp(hash,HELD_RR_ROM):(strcmp(hash,PAIR_RR_ROM)&&strcmp(hash,JOINT_RR_SCOPED_ROM))):1)||lstat(path,&st)||!S_ISREG(st.st_mode)||st.st_size<104||st.st_size>104+8*1600||((st.st_size-104)&7)||!joint_flash_bounds(route,old,next,source,first_visit))return false;
 if(pc<0x02000000u||pc>0x02040000u-JOINT_PC_SIZE||(pc&3)||w->core->busRead32(w->core,0x03005010u)!=pc)return false;
 uint32_t sb=rd32(expect+68);if(pc<sb+0x34+604&&sb+0x34<pc+JOINT_PC_SIZE)return false;
 if(!pair_snapshot_current(w,old,expect))return false;
 uint8_t*data=input(path,st.st_size),sha[32];bool ok=false;
 unsigned n=rd32(data+100);if(memcmp(data,"XGBP",4)||n>1600||104+8*n!=(unsigned)st.st_size)goto done;
 XgbaProviderSha256(old,FLASH,sha);if(memcmp(sha,data+4,32))goto done;
 XgbaProviderSha256(next,FLASH,sha);if(memcmp(sha,data+36,32))goto done;
 XgbaProviderSha256(expect,PAIR_SNAPSHOT_SIZE,sha);if(memcmp(sha,data+68,32))goto done;
 for(unsigned i=0;i<n;i++){
  const uint8_t*r=data+104+8*i;uint32_t addr=rd32(r);
  if(!joint_address(route,addr,sb,pc,source)||r[4]==r[5]||r[6]||r[7]||!append_change(w->core,&p->plan,addr,r[4],r[5]))goto done;
  for(unsigned j=0;j<i;j++)if(addr==p->plan.bytes[j].addr)goto done;
 }
 p->w=w;p->old=old;p->next=next;p->expect=expect;p->pc=pc;p->rtc_len=rtc_snapshot(w,p->rtc);if(p->rtc_len<0)goto done;
 p->after=malloc(PAIR_SNAPSHOT_SIZE);if(!p->after)goto done;
 memcpy(p->after,expect,PAIR_SNAPSHOT_SIZE);XgbaProviderSha256(next,FLASH,p->after+36);
 for(unsigned i=0;i<n;i++)p->after[PAIR_SNAPSHOT_HEAD+p->plan.bytes[i].addr-0x02000000u]=p->plan.bytes[i].after;
 ok=true;
done:free(data);return ok;
}
struct JointTransaction{struct JointPeer peer[2];struct R43Native publication;};
static bool joint_ready(void*ctx){struct JointTransaction*x=ctx;return r43_ready(&x->publication);}
static bool joint_verify(void*ctx,bool forward){
 struct JointTransaction*x=ctx;bool ok=true;
 for(unsigned i=0;i<2;i++){struct JointPeer*p=x->peer+i;uint8_t rtc[16];
  if(!pair_snapshot_current(p->w,forward?p->next:p->old,forward?p->after:p->expect)||p->w->core->busRead32(p->w->core,0x03005010u)!=p->pc||rtc_snapshot(p->w,rtc)!=p->rtc_len||(p->rtc_len&&memcmp(rtc,p->rtc,p->rtc_len)))ok=false;
 }
 return ok;
}
static bool joint_flash(void*ctx,bool forward){
 struct JointTransaction*x=ctx;bool ok=true;
 for(unsigned i=0;i<2;i++){struct JointPeer*p=x->peer+i;if(memcmp(p->old,p->next,FLASH)&&!p->w->core->savedataRestore(p->w->core,forward?p->next:p->old,FLASH,true))ok=false;}
 return ok;
}
static bool joint_ram(void*ctx,bool forward){
 struct JointTransaction*x=ctx;bool ok=true;
 for(unsigned i=0;i<2;i++){struct JointPeer*p=x->peer+i;if(!apply_plan(p->w->core,&p->plan,forward))ok=false;}
 return ok;
}
static enum R43Publish joint_publish(void*ctx){struct JointTransaction*x=ctx;return r43_publish(&x->publication);}
static enum R43Commit joint_native_commit(const char*dir,struct JointTransaction*x){
 x->publication=(struct R43Native){.candidate="candidate.json",.state="state.json",.dirfd=open(dir,O_RDONLY|O_DIRECTORY|O_NOFOLLOW),.rtc_len=0};
 static const struct R43Ops ops={joint_ready,joint_verify,joint_flash,joint_ram,joint_publish};
 enum R43Commit r=r43_transaction(&ops,x);if(x->publication.dirfd>=0)close(x->publication.dirfd);return r;
}
#endif
