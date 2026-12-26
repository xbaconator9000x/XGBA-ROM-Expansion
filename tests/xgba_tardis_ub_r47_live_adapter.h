/* Exact gate-only first resident Unbound adapter. No cross-engine assumptions
 * about native Flash checksums, pocket encryption, RTC, or compressed PC stride. */
static const unsigned UB47_LENGTHS[14]={3876,4080,4080,4080,3480,4080,4080,4080,4080,4080,4080,4080,4080,1104};
static bool ub47_bank(const uint8_t*raw,size_t*out,unsigned*generation){unsigned best=0,observed=0;bool have=false;for(unsigned bank=0;bank<2;bank++){size_t slots[14]={0};unsigned seen=0,g=0;bool bad=false,got=false;for(unsigned i=0;i<14;i++){size_t at=bank*0xe000u+i*4096u;const uint8_t*p=raw+at;unsigned id=rd16(p+0xff4),n=rd32(p+0xffc);if(rd32(p+0xff8)!=0x01121999u||id>=14){bad=true;continue;}if(n>observed)observed=n;if((seen&(1u<<id))||rd16(p+0xff6)!=r40_checksum(p,UB47_LENGTHS[id]))bad=true;if(got&&g!=n)bad=true;g=n;got=true;seen|=1u<<id;slots[id]=at;}if(bad||seen!=0x3fffu)continue;if(have&&g==best)return false;if(!have||g>best){have=true;best=g;memcpy(out,slots,sizeof slots);}}if(!have||observed>best)return false;*generation=best;return true;}
static bool ub47_ext_offsets(const size_t*slots,size_t*out){size_t n=0;const unsigned tail[][3]={{0,0xf24,0xff0},{4,0xd98,0xff0},{13,0x450,0xff0}};for(unsigned i=0;i<3;i++)for(unsigned j=tail[i][1];j<tail[i][2];j++)out[n++]=slots[tail[i][0]]+j;for(unsigned i=30;i<32;i++)for(unsigned j=0;j<0xff0;j++)out[n++]=i*4096+j;return n==0x2ea4;}
static bool ub47_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*p){
 char digest[65];hex(w->digest,digest);if(strcmp(digest,UB_GATE_ROM))return false;struct mCore*c=w->core;size_t a[14],b[14];unsigned g,n;if(!ub47_bank(old,a,&g)||!ub47_bank(next,b,&n)||g!=n||memcmp(a,b,sizeof a))return false;
 const uint8_t*sb1old=old+a[1],*sb2old=old+a[0];if(w->entered||g!=1||rd16(sb1old)!=3||rd16(sb1old+2)!=4||sb1old[4]!=4||sb1old[5]!=10||(old[a[2]+0xf]&2)||rd32(sb1old+0x34)||rd32(next+a[1]+0x34)>6||sb2old[8]!=next[a[0]+8]||sb2old[8]>1||!ub_field_ready(w,sb1old))return false;
 unsigned sb1=c->busRead32(c,0x03005008u),sb2=c->busRead32(c,0x0300500cu),pc=c->busRead32(c,0x03005010u);if(sb1<0x02000000u||sb1>0x02040000u-15720u||sb2<0x02000000u||sb2>0x02040000u-3876u||pc<0x02000000u||pc>0x02040000u-33744u)return false;
 uint8_t allow[FLASH]={0};for(unsigned i=0;i<14;i++){bool identity=i<8||(i>=10&&i<14);if(!identity&&old[a[0]+i]!=next[a[0]+i])return false;if(identity)allow[a[0]+i]=1;if(!append_change(c,p,sb2+i,old[a[0]+i],next[a[0]+i]))return false;}
 if(!r40_span(c,p,allow,old,next,a[1],0x34,604,sb1+0x34)||!append_change(c,p,0x02024029u,old[a[1]+0x34],next[a[1]+0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,p,0x02024284u+i,old[a[1]+0x38+i],next[a[1]+0x38+i]))return false;
 if(old[a[1]+0xfe5]!=next[a[1]+0xfe5]&&((old[a[1]+0xfe5]^next[a[1]+0xfe5])!=1||!(next[a[1]+0xfe5]&1)||!rd32(next+a[1]+0x34)))return false;
 if(!r40_span(c,p,allow,old,next,a[1],0xfe5,1,sb1+0xfe5))return false;
 /* Native 58-byte compressed records across the first fourteen boxes only. */
 for(unsigned i=5;i<14;i++){unsigned start=(i-5)*4080,lo=start<4?4:start,hi=start+UB47_LENGTHS[i]<24364?start+UB47_LENGTHS[i]:24364;if(lo<hi&&!r40_span(c,p,allow,old,next,a[i],lo-start,hi-lo,pc+lo))return false;}
 size_t ext[0x2ea4];if(!ub47_ext_offsets(a,ext))return false;const unsigned fields[][2]={{0x0203bb20u,450},{0x0203c228u,75},{0x0203c354u,50},{0x0203c41cu,128},{0x0203c61cu,75}};
 for(unsigned k=0;k<5;k++)for(unsigned i=0;i<fields[k][1]*4;i++){unsigned addr=fields[k][0]+i,idx=addr-0x0203b174u;if(idx>=0x2ea4)return false;size_t o=ext[idx];if(k==0)allow[o]=1;else if(old[o]!=next[o])return false;if(!append_change(c,p,addr,old[o],next[o]))return false;}
 /* Only checksum changes of active ordinary payloads. Extended tails do not
  * participate in those checksums. The native escape bit is never changed. */
 for(unsigned i=0;i<14;i++)if(memcmp(old+a[i],next+a[i],UB47_LENGTHS[i])){allow[a[i]+0xff6]=1;allow[a[i]+0xff7]=1;}
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]&&!allow[i])return false;return true;
}
