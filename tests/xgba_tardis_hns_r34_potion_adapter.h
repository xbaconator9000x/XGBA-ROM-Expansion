/* Narrow actual H&S v2.0.6 return: one Potion consumed, one Cyndaquil
 * healed 14->20. The canonical bridge checks native record transforms
 * and exact native Flash checksums before this RAM plan is considered. */
static const uint8_t *r34_sb1_at(const uint8_t *s1,const uint8_t *s2,unsigned logical){
 return logical<3968?s1+logical:s2+(logical-3968);
}
static bool r34_hns_potion_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 char hash[65];hex(w->digest,hash);if(strcmp(hash,HNS_WALK_ROM))return false;
 const uint8_t *a0=native_section(old,0,0x08012025u),*b0=native_section(next,0,0x08012025u);
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 const uint8_t *a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a0||!b0||!a||!b||!a2||!b2||a0-old!=b0-next||a-old!=b-next||a2-old!=b2-next||
    memcmp(a0,b0,0x1000)||a[0x238]!=1||b[0x238]!=1)return false;
 size_t o=a-old,o2=a2-old;unsigned start=0xe28,count=92;
 const uint8_t *am=a+0x23c,*bm=b+0x23c;
 if(rd16(am+86)!=14||rd16(am+88)!=20||rd16(bm+86)!=20||rd16(bm+88)!=20||
    (rd16(am+30)&0x3fff)!=6||(rd16(bm+30)&0x3fff)!=0||(rd16(am+30)&0xc000)!=(rd16(bm+30)&0xc000))return false;
 for(unsigned i=0;i<600;i++)if(am[i]!=bm[i]&&i!=30&&i!=31&&i!=86&&i!=87)return false;
 uint8_t ap[92*4],bp[92*4];
 for(unsigned i=0;i<count*4;i++){ap[i]=*r34_sb1_at(a,a2,start+i);bp[i]=*r34_sb1_at(b,b2,start+i);}
 unsigned sk=rd16(a0+0xac),oldqty=0,newqty=0;
 if(!hns_bag_decrease(ap,bp,count,sk,28))return false;
 for(unsigned i=0;i<count;i++){
  if(rd16(ap+4*i)==28)oldqty=rd16(ap+4*i+2)^sk;
  if(rd16(bp+4*i)==28)newqty=rd16(bp+4*i+2)^sk;
 }
 if(oldqty!=1||newqty)return false;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool pocket=(i>=o+start&&i<o+3968)||(i>=o2&&i<o2+(start+count*4-3968));
  bool party=i==o+0x23c+30||i==o+0x23c+31||i==o+0x23c+86||i==o+0x23c+87;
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
