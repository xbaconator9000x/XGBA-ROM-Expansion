#ifndef XGBA_TARDIS_ODYSSEY_LIVE_H
#define XGBA_TARDIS_ODYSSEY_LIVE_H
/* Exact native Talrega resident ABI, as reviewed by Odyssey's profile probe.
 * Canonical Python validates ownership, local pair, move IDs and semantic
 * projection before this adapter builds any live writes. Do not treat the
 * Unbound signature or compressed 58-byte cards as Odyssey. */
#define OD_NATURAL_WALK_ROM "7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6"
static const unsigned od_live_lengths[14]={3876,4080,4080,4080,3480,4080,4080,4080,4080,4080,4080,4080,4080,1104};
static unsigned od_live_checksum(const uint8_t*p,unsigned len){uint32_t sum=0;for(unsigned i=0;i<len;i+=4)sum+=rd32(p+i);return (sum+(sum>>16))&0xffffu;}
static bool od_live_bank(const uint8_t*raw,size_t*offsets,unsigned*generation){
 bool found=false;unsigned best=0,observed=0;
 for(unsigned bank=0;bank<2;bank++){
  size_t slots[14]={0};unsigned seen=0,g=0;bool bad=false,got=false;
  for(unsigned i=0;i<14;i++){
   size_t off=bank*0xe000u+i*4096u;const uint8_t*p=raw+off;unsigned id=rd16(p+0xff4),n=rd32(p+0xffc);
   if(rd32(p+0xff8)!=0x08012025u||id>=14){bad=true;continue;}
   if(n>observed)observed=n;
   if((seen&(1u<<id))||rd16(p+0xff6)!=od_live_checksum(p,od_live_lengths[id])||(got&&g!=n))bad=true;
   g=n;got=true;seen|=1u<<id;slots[id]=off;
  }
  if(bad||seen!=0x3fffu)continue;
  if(found&&g==best)return false;
  if(!found||g>best){found=true;best=g;memcpy(offsets,slots,sizeof slots);}
 }
 if(!found||observed>best)return false;
 *generation=best;return true;
}
static bool od_live_span(struct mCore*c,struct LivePlan*p,uint8_t*allow,const uint8_t*old,const uint8_t*next,size_t off,unsigned logical,unsigned n,uint32_t ram){
 for(unsigned i=0;i<n;i++){allow[off+logical+i]=1;if(!append_change(c,p,ram+i,old[off+logical+i],next[off+logical+i]))return false;}
 return true;
}
static bool od_party_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*p){
 char hash[65];hex(w->digest,hash);if(strcmp(hash,OD_NATURAL_WALK_ROM))return false;
 size_t a[14],b[14];unsigned gen=0,n=0;
 if(!od_live_bank(old,a,&gen)||!od_live_bank(next,b,&n)||gen!=n||memcmp(a,b,sizeof a))return false;
 const uint8_t*sb1old=old+a[1],*sb2old=old+a[0];bool first=!w->entered;
 if(sb2old[8]!=0||next[a[0]+8]!=0||!rd32(sb1old+0x34)||rd32(sb1old+0x34)>6||!rd32(next+a[1]+0x34)||rd32(next+a[1]+0x34)>6)return false;
 /* Natural first arrival is the already reviewed pair at Talrega. Source
  * bridge independently proves the exact custody anchor, not just count. */
 if(first&&(rd16(sb1old)!=14||rd16(sb1old+2)!=15||sb1old[4]!=3||sb1old[5]!=7||rd32(sb1old+0x34)!=2||rd16(sb1old+0x38+32)!=353||rd16(sb1old+0x38+100+32)!=354))return false;
 struct mCore*c=w->core;
 unsigned sb1=c->busRead32(c,0x03005008u),sb2=c->busRead32(c,0x0300500cu),pc=c->busRead32(c,0x03005010u);
 if(sb1<0x02000000u||sb1>0x02040000u-15720u||sb2<0x02000000u||sb2>0x02040000u-3876u||pc<0x02000000u||pc>0x02040000u-33744u)return false;
 uint8_t allow[FLASH]={0};
 for(unsigned i=0;i<14;i++){
  bool id=first&&(i<8||(i>=10&&i<14));
  if(!id&&old[a[0]+i]!=next[a[0]+i])return false;
  if(id)allow[a[0]+i]=1;
  if(!append_change(c,p,sb2+i,old[a[0]+i],next[a[0]+i]))return false;
 }
 if(!od_live_span(c,p,allow,old,next,a[1],0x34,604,sb1+0x34)||!append_change(c,p,0x02024029u,old[a[1]+0x34],next[a[1]+0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,p,0x02024284u+i,old[a[1]+0x38+i],next[a[1]+0x38+i]))return false;
 /* Exact native 14x30 plaintext cards, with no storage metadata writes.
  * Bound live write count via append_change; a large unproven transfer fails. */
 for(unsigned i=5;i<14;i++){
  unsigned start=(i-5)*4080,lo=start<4?4:start,hi=start+od_live_lengths[i]<33604?start+od_live_lengths[i]:33604;
  if(lo<hi&&!od_live_span(c,p,allow,old,next,a[i],lo-start,hi-lo,pc+lo))return false;
 }
 for(unsigned i=0;i<14;i++)if(memcmp(old+a[i],next+a[i],od_live_lengths[i])){allow[a[i]+0xff6]=1;allow[a[i]+0xff7]=1;}
 /* Odyssey's regional bag and machines are deliberately not projected into
  * suspend/resume RAM here; local gameplay may edit them natively, and the
  * bridge keeps unmatched items in escrow. Any foreign bag write is refused. */
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]&&!allow[i])return false;
 return true;
}
#endif
