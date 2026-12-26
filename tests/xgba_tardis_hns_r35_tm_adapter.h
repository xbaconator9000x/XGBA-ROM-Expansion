/* R35 narrow live TM return, intended only after canonical verified receipt. */
static const uint8_t *r35_sb1_at(const uint8_t *s1,const uint8_t *s2,unsigned logical){
 return logical<3968?s1+logical:s2+(logical-3968);
}
static bool r35_hns_tm_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 char hash[65];hex(w->digest,hash);if(strcmp(hash,HNS_WALK_ROM))return false;
 const uint8_t *a0=native_section(old,0,0x08012025u),*b0=native_section(next,0,0x08012025u);
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 const uint8_t *a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a0||!b0||!a||!b||!a2||!b2||a0-old!=b0-next||a-old!=b-next||a2-old!=b2-next||
    memcmp(a0,b0,0x1000)||a[0x238]!=1||b[0x238]!=1)return false;
 size_t o=a-old,o2=a2-old;unsigned start=0xaa0,count=160;
 const uint8_t *am=a+0x23c,*bm=b+0x23c;
 /* Only active Cyndaquil's checked canonical record may change; the
  * Python bridge verifies the decoded move/PP and all stable fields. */
 if(memcmp(am+100,bm+100,500)||!memcmp(am,bm,100))return false;
 uint8_t ap[160*4],bp[160*4];
 for(unsigned i=0;i<count*4;i++){ap[i]=*r35_sb1_at(a,a2,start+i);bp[i]=*r35_sb1_at(b,b2,start+i);}
 unsigned sk=rd16(a0+0xac),oldqty=0,newqty=0;
 if(!hns_bag_decrease(ap,bp,count,sk,616))return false;
 for(unsigned i=0;i<count;i++){
  if(rd16(ap+4*i)==616)oldqty=rd16(ap+4*i+2)^sk;
  if(rd16(bp+4*i)==616)newqty=rd16(bp+4*i+2)^sk;
 }
 if(oldqty!=1||newqty)return false;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool pocket=i>=o+start&&i<o+start+count*4;
  bool party=i>=o+0x23c&&i<o+0x23c+100;
  bool crc=(i>=o+0xff6&&i<o+0xff8)||(i>=o2+0xff6&&i<o2+0xff8);
  if(!pocket&&!party&&!crc)return false;
 }
 struct mCore *c=w->core;uint32_t sb1=c->busRead32(c,0x030041d8u),sb2=c->busRead32(c,0x030041d4u);
 if(sb1<0x02000000u||sb1>0x02040000u-0x3d00u||sb2<0x02000000u||sb2>0x02040000u-0x100u)return false;
 for(unsigned i=0;i<14;i++)if(c->busRead8(c,sb2+i)!=a0[i])return false;
 unsigned lk=c->busRead16(c,sb2+0xac);
 if(!append_change(c,plan,sb1+0x238,1,1)||!append_change(c,plan,0x020342a4u,1,1))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x23c+i,am[i],bm[i])||!append_change(c,plan,0x02034764u+i,am[i],bm[i]))return false;
 for(unsigned i=0;i<count;i++){
  unsigned n=4*i,addr=sb1+start+n,ai=rd16(ap+n),bi=rd16(bp+n),aq=rd16(ap+n+2)^sk^lk,bq=rd16(bp+n+2)^sk^lk;
  if(!append_change(c,plan,addr,(uint8_t)ai,(uint8_t)bi)||!append_change(c,plan,addr+1,ai>>8,bi>>8)||
     !append_change(c,plan,addr+2,(uint8_t)aq,(uint8_t)bq)||!append_change(c,plan,addr+3,aq>>8,bq>>8))return false;
 }
 return plan->n>0;
}
