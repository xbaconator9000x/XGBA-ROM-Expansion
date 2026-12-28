#ifndef XGBA_PC_JOINT_GUARD_H
#define XGBA_PC_JOINT_GUARD_H
#include "xgba_pc_page_guard.h"

/* Independent destination projection guard for the unified regional owner.
 * This is a byte/alias contract, not portal admission or ownership authority.
 * The trusted owner must separately validate species, item and local custody,
 * the whole frozen paired snapshot, the native route event and durable CAS. */
struct XjSpan {unsigned off,len;};
static bool xj_span(unsigned addr,unsigned width,unsigned*out){
 if(addr<0x02000000u||width>XGBA_PC_EW||addr-0x02000000u>XGBA_PC_EW-width)return false;
 *out=addr-0x02000000u;return true;
}
static bool xj_within(unsigned i,struct XjSpan s){return i>=s.off&&i-s.off<s.len;}
static bool xj_overlap(struct XjSpan a,struct XjSpan b){return a.off<b.off+b.len&&b.off<a.off+a.len;}
static bool xj_disjoint(const struct XjSpan*s,unsigned n){
 for(unsigned i=0;i<n;i++)for(unsigned j=0;j<i;j++)if(xj_overlap(s[i],s[j]))return false;
 return true;
}
static bool xj_reviewed_row(unsigned profile,bool items,unsigned id){
 return !id||(profile==1?(items?id==13:id>=1&&id<=4):(!items&&(id==1||id==3||id==4)));
}
/* Independently reconstruct the only permitted compacted shared-pocket
 * projection from the two fully mirrored native arrays. Existing local
 * records may shift only as a consequence of shared stack removal; identity,
 * quantity, order and other pockets remain immutable. The canonical owner
 * decides which reviewed shared quantities are actually owned. */
struct XjBagRow {uint16_t id,qty;};
enum { XJ_MAX_POCKET=450 };
static bool xj_row_equal(struct XjBagRow a,struct XjBagRow b){
 return a.id==b.id&&a.qty==b.qty;
}
static bool xj_pocket_valid(const struct XjBagRow *rows,unsigned n){
 bool vacant=false;
 for(unsigned i=0;i<n;i++){
  if(!rows[i].id){if(rows[i].qty)return false;vacant=true;continue;}
  if(vacant||!rows[i].qty||rows[i].qty>999)return false;
  for(unsigned j=0;j<i;j++)if(rows[j].id==rows[i].id)return false;
 }
 return true;
}
static bool xj_compact_projection(unsigned profile,bool items,const struct XjBagRow *before,
 const struct XjBagRow *after,unsigned n){
 if(n>XJ_MAX_POCKET||!xj_pocket_valid(before,n)||!xj_pocket_valid(after,n))return false;
 /* The only reviewed shared IDs in this narrow paired ABI are 1..4
  * (Ghost excludes 2), or RR Potion 13. All other rows remain local. */
 unsigned wanted[14]={0};
 struct XjBagRow expected[XJ_MAX_POCKET];
 for(unsigned i=0;i<n;i++){
  unsigned id=after[i].id;
  if(id&&xj_reviewed_row(profile,items,id)){
   if(after[i].qty>99)return false;
   wanted[id]=after[i].qty;
  }
 }
 for(unsigned i=0;i<n;i++){
  unsigned id=before[i].id;
  expected[i]=before[i];
  if(id&&xj_reviewed_row(profile,items,id)){
   /* Preserve the previous strict projection bound for changed stacks. */
   if(before[i].qty>99)return false;
   expected[i]=wanted[id]?(struct XjBagRow){id,wanted[id]}:(struct XjBagRow){0,0};
   wanted[id]=0;
  }
 }
 for(unsigned id=1;id<14;id++)if(wanted[id]){
  unsigned i=0;while(i<n&&expected[i].id)i++;
  if(i==n)return false;
  expected[i]=(struct XjBagRow){id,wanted[id]};
 }
 unsigned k=0;
 for(unsigned i=0;i<n;i++)if(expected[i].id)expected[k++]=expected[i];
 while(k<n)expected[k++]=(struct XjBagRow){0,0};
 for(unsigned i=0;i<n;i++)if(!xj_row_equal(expected[i],after[i]))return false;
 return true;
}
/* Native extended RR bytes are split between three active-section tails
 * and fixed extra sectors, never an invented contiguous Flash offset. */
static bool xj_rr_extension(const unsigned*sectors,unsigned*out){
 unsigned at=0;
 const unsigned ids[]={0,4,13},starts[]={0xf24,0xd98,0x450};
 for(unsigned i=0;i<3;i++)for(unsigned k=starts[i];k<0xff0;k++)out[at++]=sectors[ids[i]]+k;
 for(unsigned i=30;i<=31;i++)for(unsigned k=0;k<0xff0;k++)out[at++]=i*0x1000+k;
 return at==0x2ea4;
}
static bool xj_bag(unsigned profile,const uint8_t*before,const uint8_t*after,
 const uint8_t*a,const uint8_t*b,const unsigned*sectors,unsigned sb1,unsigned sb2,
 struct XjSpan*ram_spans,unsigned*ram_count,uint8_t*flash_allow){
 unsigned ext[0x2ea4];
 if(profile==1){
  static const uint8_t zero[16]={0};
  if(!xj_rr_extension(sectors,ext))return false;
  for(unsigned i=30;i<=31;i++)if(memcmp(a+i*0x1000+0xff0,zero,16)||memcmp(b+i*0x1000+0xff0,zero,16))return false;
 }
 uint16_t saved_key=profile==2?xpg16(a+sectors[0]+0xf20):0;
 uint16_t live_key=profile==2?xpg16(before+sb2+0xf20):0;
 if(profile==2&&(xpg16(b+sectors[0]+0xf20)!=saved_key||xpg16(after+sb2+0xf20)!=live_key))return false;
 /* Existing complete pocket mirrors checked, but only reviewed shared
  * pockets may change. Key/TM/berries remain byte-exact; local rows in a
  * mutable pocket may shift only by deterministic shared-row compaction. */
 const unsigned rra[]={0x3bb20,0x3c228,0x3c354,0x3c41c,0x3c61c};
 const unsigned rrc[]={450,75,50,128,75};
 const unsigned gga[]={0x310,0x3b8,0x430,0x464,0x54c};
 const unsigned ggc[]={42,30,13,58,43};
 for(unsigned p=0;p<5;p++){
  unsigned off=profile==1?rra[p]:sb1+gga[p],count=profile==1?rrc[p]:ggc[p];
  bool mutable_pocket=p==2||(profile==1&&p==0);
  if(count>XJ_MAX_POCKET||off>XGBA_PC_EW-count*4)return false;
  struct XjBagRow old_rows[XJ_MAX_POCKET],new_rows[XJ_MAX_POCKET];bool changed=false;
  /* All pocket spans participate in alias disjointness, including unchanged local pockets. */
  ram_spans[(*ram_count)++]=(struct XjSpan){off,count*4};
  for(unsigned j=0;j<count;j++){
   unsigned fa[4];uint8_t old[4],next[4];
   for(unsigned k=0;k<4;k++){
    fa[k]=profile==1?ext[off-0x3b174+j*4+k]:sectors[1]+gga[p]+j*4+k;
    old[k]=a[fa[k]];next[k]=b[fa[k]];
   }
   unsigned l=off+j*4,id=xpg16(old),nid=xpg16(next),q=xpg16(old+2)^saved_key,nq=xpg16(next+2)^saved_key;
   if(xpg16(before+l)!=id||(xpg16(before+l+2)^live_key)!=q||
      xpg16(after+l)!=nid||(xpg16(after+l+2)^live_key)!=nq)return false;
   old_rows[j]=(struct XjBagRow){id,q};new_rows[j]=(struct XjBagRow){nid,nq};
   if(memcmp(old,next,4)){
    if(!mutable_pocket)return false;
    changed=true;
    for(unsigned k=0;k<4;k++)flash_allow[fa[k]]=1;
   }
  }
  if(changed&&!xj_compact_projection(profile,p==0,old_rows,new_rows,count))return false;
 }
 return true;
}
/* Validate the complete before/after destination projection of R118's
 * combined party/PC and regional bag plan. All unowned bytes are immutable.
 * The source must be unchanged in its independent full snapshot. */
static bool xgba_pc_joint_guard_scratch(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n,uint32_t scratch){
 if(!before||!after||n!=XGBA_PC_SNAPSHOT_BYTES||(profile!=1&&profile!=2))return false;
 if(memcmp(before+XGBA_PC_EW,after+XGBA_PC_EW,XGBA_PC_IW)||
    memcmp(before+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,after+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,n-XGBA_PC_FLASH_AT-XGBA_PC_FLASH)||
    xpg32(before+0x370b8)!=scratch||xpg32(after+0x370b8)!=scratch||
    xpg32(before+XGBA_PC_EW+0x30f0)!=0x08056535u||xpg32(before+XGBA_PC_EW+0x30f4)!=0x080565b5u)return false;
 const unsigned *length=profile==1?xpg_rr:xpg_gg;
 unsigned sb1,sb2,pc;
 if(!xj_span(xpg32(before+XGBA_PC_EW+0x5008),0x3d68,&sb1)||
    !xj_span(xpg32(before+XGBA_PC_EW+0x500c),0xf24,&sb2)||
    !xj_span(xpg32(before+XGBA_PC_EW+0x5010),XGBA_PC_STORAGE,&pc)||
    ((sb1|sb2|pc)&3))return false;
 struct XjSpan blocks[]={{sb1,0x3d68},{sb2,0xf24},{pc,XGBA_PC_STORAGE}};
 if(!xj_disjoint(blocks,3))return false;
 struct XjSpan spans[10]={{sb1+0x34,604},{0x24029,1},{0x24284,600},{pc,XGBA_PC_STORAGE},{0x370b8,4}};
 unsigned span_count=5;
 const uint8_t*a=before+XGBA_PC_FLASH_AT,*b=after+XGBA_PC_FLASH_AT;
 unsigned sa[14],sb[14];uint32_t ga,gb;
 if(!xpg_bank(a,length,sa,&ga)||!xpg_bank(b,length,sb,&gb)||ga!=gb||memcmp(sa,sb,sizeof sa))return false;
 unsigned po=sa[1]+0x34;
 if(xpg32(a+po)>6||xpg32(b+po)>6||
    before[0x24029]!=a[po]||after[0x24029]!=b[po]||
    memcmp(before+sb1+0x34,a+po,604)||memcmp(after+sb1+0x34,b+po,604)||
    memcmp(before+0x24284,a+po+4,600)||memcmp(after+0x24284,b+po+4,600))return false;
 unsigned pos=0;
 for(unsigned i=5;i<14;i++){
  if(memcmp(before+pc+pos,a+sa[i],length[i])||memcmp(after+pc+pos,b+sa[i],length[i]))return false;
  pos+=length[i];
 }
 if(pos!=XGBA_PC_STORAGE)return false;
 /* Byte mask covers only actual authenticated section data and checksums,
  * not the inactive bank, previous-generation sectors or unowned tails. */
 uint8_t allow[XGBA_PC_FLASH]={0};
 memset(allow+po,1,604);memset(allow+sa[1]+0xff6,1,2);
 for(unsigned i=5;i<14;i++){memset(allow+sa[i],1,length[i]);memset(allow+sa[i]+0xff6,1,2);}
 if(!xj_bag(profile,before,after,a,b,sa,sb1,sb2,spans,&span_count,allow)||span_count!=10||!xj_disjoint(spans,span_count))return false;
 /* Fixed extended pockets must not alias any SaveBlock or storage. The
  * Ghost pockets intentionally reside within SaveBlock1. */
 if(profile==1)for(unsigned i=5;i<10;i++)for(unsigned j=0;j<3;j++)if(xj_overlap(spans[i],blocks[j]))return false;
 for(unsigned i=0;i<XGBA_PC_EW;i++)if(before[i]!=after[i]){
  bool allowed=false;for(unsigned j=0;j<4;j++)allowed|=xj_within(i,spans[j]);
  allowed|=xj_within(i,spans[7]); /* balls, both worlds */
  if(profile==1)allowed|=xj_within(i,spans[5]); /* RR items */
  if(!allowed)return false;
 }
 for(unsigned i=0;i<XGBA_PC_FLASH;i++)if(a[i]!=b[i]&&!allow[i])return false;
 return true;
}
static bool xgba_pc_joint_guard(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n){
 return xgba_pc_joint_guard_scratch(profile,before,after,n,0);
}
/* A prior departure receipt exists only within the same resident host.
 * Begin after the exact paired owner publication is acknowledged; freeze
 * at the black midpoint after the source's last native frame. The target
 * can subsequently contain the prior selected route, not just cold-board
 * coordinates. Full frozen snapshot and Flash digests bind that exception
 * to the exact previously departed core. The caller supplies hashes from
 * actual native memory; neither this receipt nor its selected route comes
 * from a guest command. */
enum { XJ_DEPARTURE_EMPTY=0, XJ_DEPARTURE_PENDING=1, XJ_DEPARTURE_FROZEN=2 };
struct XjDeparture {
 unsigned state,world,peer;
 uint64_t generation;
 uint32_t scratch;
 uint8_t flash_sha[32],frozen_sha[32];
};
static bool xj_pair_routes(unsigned world,unsigned peer){
 return (world==3&&peer==6)||(world==6&&peer==3);
}
static bool xj_portal_scratch(unsigned profile,uint32_t v,unsigned selected){
 if(profile!=1&&profile!=2)return false;
 unsigned world=profile==1?6:3,coord=profile==1?20:25;
 if(selected&&!xj_pair_routes(world,selected))return false;
 return !v||v==((14u<<16)|coord)||(selected&&v==((14u<<16)|selected));
}
static bool xj_departure_begin(struct XjDeparture*d,unsigned world,unsigned peer,
 uint64_t generation,const uint8_t*flash_sha){
 if(!d||!flash_sha||!xj_pair_routes(world,peer)||!generation||generation==UINT64_MAX||
    d->state==XJ_DEPARTURE_PENDING)return false;
 memset(d,0,sizeof(*d));d->state=XJ_DEPARTURE_PENDING;d->world=world;d->peer=peer;d->generation=generation;
 memcpy(d->flash_sha,flash_sha,32);return true;
}
static bool xj_departure_freeze(struct XjDeparture*d,unsigned world,unsigned peer,
 uint64_t generation,uint32_t scratch,const uint8_t*flash_sha,const uint8_t*frozen_sha){
 if(!d||!flash_sha||!frozen_sha||d->state!=XJ_DEPARTURE_PENDING||d->world!=world||d->peer!=peer||
    d->generation!=generation||!xj_portal_scratch(world==6?1:2,scratch,peer)||
    memcmp(d->flash_sha,flash_sha,32))return false;
 memcpy(d->frozen_sha,frozen_sha,32);d->scratch=scratch;d->state=XJ_DEPARTURE_FROZEN;return true;
}
static bool xj_departure_matches(const struct XjDeparture*d,unsigned world,unsigned peer,
 uint64_t generation,uint32_t scratch,const uint8_t*flash_sha,const uint8_t*frozen_sha){
 return d&&flash_sha&&frozen_sha&&d->state==XJ_DEPARTURE_FROZEN&&xj_pair_routes(world,peer)&&
        d->world==world&&d->peer==peer&&d->generation!=UINT64_MAX&&d->generation+1==generation&&
        d->scratch==scratch&&!memcmp(d->flash_sha,flash_sha,32)&&!memcmp(d->frozen_sha,frozen_sha,32);
}
/* Native portal scratch remains immutable in the whole before/after guard.
 * selected is zero for normal cold boarding. Nonzero is permitted only
 * downstream of an authenticated exact frozen departure witness. */
static bool xgba_pc_joint_guard_portal_selected(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n,unsigned selected){
 if(!before||!after||n!=XGBA_PC_SNAPSHOT_BYTES||(profile!=1&&profile!=2))return false;
 uint32_t v=xpg32(before+0x370b8);
 return xj_portal_scratch(profile,v,selected)&&xgba_pc_joint_guard_scratch(profile,before,after,n,v);
}
static bool xgba_pc_joint_guard_portal(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n){
 return xgba_pc_joint_guard_portal_selected(profile,before,after,n,0);
}
/* In the closed field after walking out, the native script can leave the
 * exact Pallet coordinates or its selected other route in the same scratch
 * words. These are not a partial or completed PC selector response. */
static bool xj_portal_idle_scratch(unsigned profile,uint32_t v){
 if(profile!=1&&profile!=2)return false;
 return !v||v==((14u<<16)|(profile==1?20u:25u))||v==((14u<<16)|(profile==1?3u:6u));
}
static bool xgba_pc_joint_guard_portal_save(unsigned profile,const uint8_t*raw,size_t n){
 if(!raw||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 uint32_t v=xpg32(raw+0x370b8);
 return xj_portal_idle_scratch(profile,v)&&xgba_pc_joint_guard_scratch(profile,raw,raw,n,v);
}
/* Cold active field admission must not require any particular map, portal
 * sprite, or previously retained script scratch. Continue supplies the saved
 * coordinates and full native mirrors; the caller additionally authenticates
 * the final mounted cartridge, owner Flash, and non-boarded native context. */
static bool xgba_pc_joint_guard_cold_field(unsigned profile,const uint8_t*raw,size_t n){
 if(!xgba_pc_joint_guard(profile,raw,raw,n))return false;
 unsigned sections[14],sb;uint32_t gen;
 const uint8_t*f=raw+XGBA_PC_FLASH_AT;
 if(!xpg_bank(f,profile==1?xpg_rr:xpg_gg,sections,&gen)||
    !xj_span(xpg32(raw+XGBA_PC_EW+0x5008),0x3d68,&sb))return false;
 const uint8_t*p=f+sections[1];
 return xpg16(p)<0x8000u&&xpg16(p+2)<0x8000u&&p[4]!=0xff&&p[5]!=0xff&&!memcmp(raw+sb,p,6);
}
#endif
