/* R40 UNCOMPILED diagnostic draft. Canonical bridge must validate both Flash snapshots.
 * No production profile changes. Review native addresses and checksum semantics
 * on the exact candidate before enabling. */
#define R40_EE_ROM "28df2e04f464104eb08801c6f96738916a3577b7872140c96bafdefef3786afc"
static bool r40_span(struct mCore *c,struct LivePlan *p,uint8_t *allow,const uint8_t *old,const uint8_t *next,size_t o,unsigned logical,unsigned count,uint32_t ram){
 if(o>FLASH||logical>FLASH-o||count>FLASH-o-logical)return false;
 for(unsigned i=0;i<count;i++){allow[o+logical+i]=1;if(!append_change(c,p,ram+i,old[o+logical+i],next[o+logical+i]))return false;}return true;
}
/* Independently match the canonical native Flash validation: a complete
 * unique bank of 14 checksummed sectors; reject equal-generation twins or a
 * newer incomplete/corrupt generation. Do not assemble a bank across slots. */
static const unsigned R40_EE_LENGTHS[14]={3884,3968,3968,3968,3664,3968,3968,3968,3968,3968,3968,3968,3968,2400};
static const unsigned R40_HNS_LENGTHS[14]={3892,3968,3968,3968,3856,3968,3968,3968,3968,3968,3968,3968,3968,2400};
static unsigned r40_checksum(const uint8_t *p,unsigned length){
 uint32_t sum=0;
 for(unsigned i=0;i<length;i+=4)sum+=rd32(p+i);
 return (sum+(sum>>16))&0xffffu;
}
static bool r40_select_bank(const uint8_t *raw,const unsigned *lengths,size_t *offsets,unsigned *generation){
 unsigned best=0,observed=0;bool have=false;
 for(unsigned bank=0;bank<2;bank++){
  size_t slots[14]={0};unsigned seen=0,gen=0;bool bad=false,got=false;
  for(unsigned i=0;i<14;i++){
   size_t off=bank*0xe000u+i*4096u;const uint8_t *p=raw+off;
   unsigned id=rd16(p+0xff4);unsigned g=rd32(p+0xffc);
   if(rd32(p+0xff8)!=0x08012025u||id>=14){bad=true;continue;}
   if(g>observed)observed=g;
   if((seen&(1u<<id))||rd16(p+0xff6)!=r40_checksum(p,lengths[id]))bad=true;
   if(got&&gen!=g)bad=true;
   gen=g;got=true;seen|=1u<<id;slots[id]=off;
  }
  if(bad||seen!=0x3fffu)continue;
  if(have&&gen==best)return false;
  if(!have||gen>best){have=true;best=gen;memcpy(offsets,slots,sizeof slots);}
 }
 if(!have||observed>best)return false;
 *generation=best;return true;
}
static bool r40_sections(const uint8_t *old,const uint8_t *next,const unsigned *lengths,const uint8_t **a,const uint8_t **b,size_t *offsets,unsigned *gen){
 size_t other[14];unsigned nextgen=0;
 if(!r40_select_bank(old,lengths,offsets,gen)||!r40_select_bank(next,lengths,other,&nextgen)||nextgen!=*gen)return false;
 for(unsigned i=0;i<14;i++){
  if(offsets[i]!=other[i])return false;
  a[i]=old+offsets[i];b[i]=next+other[i];
 }
 return true;
}
static bool r40_finish(const uint8_t *old,const uint8_t *next,uint8_t *allow,const size_t *offsets){
 for(unsigned id=0;id<14;id++){
  bool changed=false;
  for(unsigned j=0;j<0xff4;j++)if(old[offsets[id]+j]!=next[offsets[id]+j]){changed=true;break;}
  if(changed){allow[offsets[id]+0xff6]=1;allow[offsets[id]+0xff7]=1;}
 }
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]&&!allow[i])return false;
 return true;
}
static bool r40_pocket(struct mCore *c,struct LivePlan *p,uint8_t *allow,const uint8_t **a,const uint8_t **b,const size_t *offsets,unsigned sb1,unsigned start,unsigned count,unsigned sk,unsigned lk){
 for(unsigned i=0;i<count;i++){
  unsigned z=start+4*i,id=1+z/3968,rel=z%3968;
  if(id>4||rel>3964)return false;
  unsigned ai=rd16(a[id]+rel),bi=rd16(b[id]+rel),aq=rd16(a[id]+rel+2)^sk^lk,bq=rd16(b[id]+rel+2)^sk^lk;
  for(unsigned j=0;j<4;j++)allow[offsets[id]+rel+j]=1;
  if(!append_change(c,p,sb1+z,ai,bi)||!append_change(c,p,sb1+z+1,ai>>8,bi>>8)||!append_change(c,p,sb1+z+2,aq,bq)||!append_change(c,p,sb1+z+3,aq>>8,bq>>8))return false;
 }
 return true;
}
static bool ee_r40_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *p){
 char hash[65];hex(w->digest,hash);if(strcmp(hash,R40_EE_ROM))return false;
 struct mCore *c=w->core;
 if(c->busRead32(c,0x030066d0u)!=0x08191119u||c->busRead32(c,0x030066d4u)!=0x08193c89u)return false;
 unsigned slot=c->busRead8(c,0x020015c4u+5);if(slot>=16)return false;
 unsigned obj=0x020015f4u+36*slot;
 if(c->busRead8(c,obj+8)!=255||c->busRead8(c,obj+9)!=9||c->busRead8(c,obj+10)!=0||c->busRead16(c,obj+16)!=9||c->busRead16(c,obj+18)!=24)return false;
 const uint8_t *a[14],*b[14];size_t offsets[14];unsigned gen=0;
 if(!r40_sections(old,next,R40_EE_LENGTHS,a,b,offsets,&gen))return false;
 if(rd16(a[1])!=2||rd16(a[1]+2)!=17||a[1][4]!=0||a[1][5]!=9||a[1][0x234]>6||b[1][0x234]>6||a[0][8]!=b[0][8]||a[0][8]>1||c->busRead8(c,0x020015c4u+7)!=a[0][8])return false;
 unsigned sb1=c->busRead32(c,0x030051d4u),sb2=c->busRead32(c,0x030051d0u),pc=c->busRead32(c,0x030051d8u);
 if(sb1<0x02000000u||sb1>0x02040000u-15400u||sb2<0x02000000u||sb2>0x02040000u-3884u||pc<0x02000000u||pc>0x02040000u-34144u)return false;
 uint8_t allow[FLASH]={0};bool first=!w->entered;
 const unsigned flag=0x137c-3968;
 if(first&&(gen!=1||a[1][0x234]||(a[2][flag]&1)||!fr_live_name(a[0])||!fr_live_name(b[0])))return false;
 for(unsigned i=0;i<14;i++)if(i!=9){bool id=first&&(i<8||(i>=10&&i<14));if(!id&&a[0][i]!=b[0][i])return false;if(id)allow[offsets[0]+i]=1;if(!append_change(c,p,sb2+i,a[0][i],b[0][i]))return false;}
 if(rd16(a[0]+0xac)!=rd16(b[0]+0xac))return false;
 unsigned sk=rd16(a[0]+0xac),lk=c->busRead16(c,sb2+0xac);
 if(!r40_span(c,p,allow,old,next,offsets[1],0x234,1,sb1+0x234)||!append_change(c,p,0x02031b54u,a[1][0x234],b[1][0x234]))return false;
 if(!r40_span(c,p,allow,old,next,offsets[1],0x238,600,sb1+0x238))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,p,0x02031b64u+i,a[1][0x238+i],b[1][0x238+i]))return false;
 if(a[2][flag]!=b[2][flag]&&(!first||((a[2][flag]^b[2][flag])!=1)||!(b[2][flag]&1)||!b[1][0x234]))return false;
 if(!r40_span(c,p,allow,old,next,offsets[2],flag,1,sb1+0x137c))return false;
 static const unsigned pockets[][2]={{0x560,30},{0x650,16},{0x690,64},{0x790,46}};
 for(unsigned k=0;k<4;k++)if(!r40_pocket(c,p,allow,a,b,offsets,sb1,pockets[k][0],pockets[k][1],sk,lk))return false;
 /* Exactly 14 boxes, 420 x 80-byte records; storage metadata and fusion untouched. */
 for(unsigned id=5;id<14;id++){
  unsigned start=(id-5)*3968,lo=start<4?4:start,hi=start+3968<33604?start+3968:33604;
  if(lo<hi&&!r40_span(c,p,allow,old,next,offsets[id],lo-start,hi-lo,pc+lo))return false;
 }
 return r40_finish(old,next,allow,offsets);
}
/* H&S return supports party and all five shared bag arrays only. PC layout
 * changes fail closed until the exact native H&S storage ABI is verified. */
static bool r40_home_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *p){
 char hash[65];hex(w->digest,hash);if(strcmp(hash,HNS_WALK_ROM))return false;
 struct mCore*c=w->core;
 const uint8_t *a[14],*b[14];size_t offsets[14];unsigned gen=0;
 if(!r40_sections(old,next,R40_HNS_LENGTHS,a,b,offsets,&gen)||memcmp(a[0],b[0],0x1000)||a[1][0x238]>6||b[1][0x238]>6)return false;
 unsigned sb1=c->busRead32(c,0x030041d8u),sb2=c->busRead32(c,0x030041d4u);
 if(sb1<0x02000000u||sb1>0x02040000u-0x3d00u||sb2<0x02000000u||sb2>0x02040000u-0x100u)return false;
 for(unsigned i=0;i<14;i++)if(c->busRead8(c,sb2+i)!=a[0][i])return false;
 uint8_t allow[FLASH]={0};
 if(!r40_span(c,p,allow,old,next,offsets[1],0x238,1,sb1+0x238)||!append_change(c,p,0x020342a4u,a[1][0x238],b[1][0x238])||!r40_span(c,p,allow,old,next,offsets[1],0x23c,600,sb1+0x23c))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,p,0x02034764u+i,a[1][0x23c+i],b[1][0x23c+i]))return false;
 static const unsigned fields[][2]={{0x564,236},{0xa04,39},{0xaa0,160},{0xd20,66},{0xe28,92}};
 unsigned sk=rd16(a[0]+0xac),lk=c->busRead16(c,sb2+0xac);
 for(unsigned k=0;k<5;k++)if(!r40_pocket(c,p,allow,a,b,offsets,sb1,fields[k][0],fields[k][1],sk,lk))return false;
 return r40_finish(old,next,allow,offsets);
}
