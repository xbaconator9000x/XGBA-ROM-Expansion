#ifndef XGBA_GUEST_LIVE_GUARD_H
#define XGBA_GUEST_LIVE_GUARD_H
/* Independent native candidate domain guard for exact visual FR/UB/OD.
 * Does not authorize a route or infer Pokémon/item semantics. Caller must
 * authenticate the owner candidate, exact cartridge and paused core. */
#define XGL_EW 0x40000u
#define XGL_IW 0x8000u
#define XGL_FLASH 0x20000u
#define XGL_FA (XGL_EW+XGL_IW)
#define XGL_N (XGL_FA+XGL_FLASH+240u*160u*3u)
static const unsigned xgl_regular[14]={3876,3968,3968,3968,3816,3968,3968,3968,3968,3968,3968,3968,3968,2000};
static const unsigned xgl_ub[14]={3876,4080,4080,4080,3480,4080,4080,4080,4080,4080,4080,4080,4080,1104};
static const unsigned xgl_od[14]={3876,4080,4080,4080,3480,4080,4080,4080,4080,4080,4080,4080,4080,1104};
static unsigned xgl_crc(const uint8_t*p,unsigned n){uint32_t v=0;for(unsigned i=0;i<n;i+=4)v+=rd32(p+i);return ((v>>16)+(v&65535))&65535;}
static bool xgl_bank(const uint8_t*f,const unsigned*l,unsigned sig,unsigned*slots,unsigned*gen){
 bool got=false;unsigned newest=0,best=0;
 for(unsigned base=0;base<0x1c000;base+=0xe000){
  unsigned ids=0,g=0,at[14]={0};bool ok=true,seen=false;
  for(unsigned i=0;i<14;i++){
   unsigned a=base+i*4096,k=rd16(f+a+0xff4),n=rd32(f+a+0xffc);
   if(rd32(f+a+0xff8)!=sig||k>=14){ok=false;continue;}
   if(n>newest)newest=n;if((ids&(1u<<k))||xgl_crc(f+a,l[k])!=rd16(f+a+0xff6))ok=false;
   if(seen&&g!=n)ok=false;seen=true;g=n;ids|=1u<<k;at[k]=a;
  }
  if(!ok||ids!=0x3fff)continue;
  if(got&&g==best)return false;
  if(!got||g>best){got=true;best=g;memcpy(slots,at,sizeof at);}
 }
 if(!got||newest>best)return false;*gen=best;return true;
}
static bool xgl_span(unsigned a,unsigned n){return a>=0x02000000u&&a<=0x02040000u-n&&n<=XGL_EW;}
static bool xgl_mirror(const uint8_t*a,const uint8_t*b,uint8_t*mask,unsigned ptr,const uint8_t*old,const uint8_t*next,unsigned n){
 if(!xgl_span(ptr,n))return false;unsigned off=ptr-0x02000000u;
 if(memcmp(a+off,old,n)||memcmp(b+off,next,n))return false;
 for(unsigned i=0;i<n;i++){if(mask[off+i])return false;mask[off+i]=1;}return true;
}
static bool xgl_pc(const uint8_t*f,const unsigned*s,const unsigned*l,uint8_t*out){
 unsigned pos=0;for(unsigned i=5;i<14;i++){if(pos+l[i]>33744)return false;memcpy(out+pos,f+s[i],l[i]);pos+=l[i];}return pos==33744;
}
struct XglPocket{unsigned addr,count,section,off,rule1,rule2;};
static bool xgl_allowed(unsigned item,const struct XglPocket*p){return item&&(item==p->rule1||item==p->rule2);}
static bool xgl_rows(const uint8_t*a,const uint8_t*b,unsigned n,unsigned key,const struct XglPocket*p,bool reusable,bool key_pocket,bool*has_case,bool*has_tm){
 unsigned i=0,j=0;bool va=false,vb=false;
 for(unsigned k=0;k<n;k++){
  unsigned x=rd16(a+4*k),y=rd16(b+4*k),qx=rd16(a+4*k+2)^key,qy=rd16(b+4*k+2)^key;
  if((!x)!=(!qx)||(!y)!=(!qy)||(x&&(va||qx>999))||(y&&(vb||qy>999)))return false;
  if(!x)va=true;if(!y)vb=true;
  for(unsigned z=0;z<k;z++)if((x&&rd16(a+4*z)==x)||(y&&rd16(b+4*z)==y))return false;
  if(xgl_allowed(x,p)&&(qx>99||(reusable&&qx!=1)))return false;
  if(xgl_allowed(y,p)&&(qy>99||(reusable&&qy!=1)))return false;
  if(reusable&&xgl_allowed(y,p))*has_tm=true;
  if(p->rule1==305&&y==305)*has_tm=true;
  if(key_pocket&&x==364&&qx==1&&y==364&&qy==1)*has_case=true;
 }
 /* Every non-shared local row remains in exact relative order, ID and qty. */
 for(;;){
  while(i<n&&(!rd16(a+4*i)||xgl_allowed(rd16(a+4*i),p)))i++;
  while(j<n&&(!rd16(b+4*j)||xgl_allowed(rd16(b+4*j),p)))j++;
  if(i==n||j==n)return i==n&&j==n;
  if(memcmp(a+4*i,b+4*j,4))return false;i++;j++;
 }
}
/* Exact prepared EE has a different native layout, encrypted bag key,
 * repeated physical shared stacks up to 999 and preserved fusion storage.
 * Keep policy pins independent of Python candidate construction. */
static bool xgl_ee_shared(unsigned p,unsigned id){
 if(p==0)return (id>=28&&id<=34)||(id>=43&&id<=52)||(id>=114&&id<=116)||(id>=211&&id<=214)||id==216||id==217;
 if(p==2)return id>=1&&id<=4;
 if(p==3)return id>=582&&id<=631;
 if(p==4)return id>=514&&id<=523;
 return false;
}
static bool xgl_ee_rows(const uint8_t*a,const uint8_t*b,unsigned n,unsigned key,unsigned pocket){
 unsigned i=0,j=0;
 for(unsigned k=0;k<n;k++){
  unsigned x=rd16(a+4*k),y=rd16(b+4*k),qx=rd16(a+4*k+2)^key,qy=rd16(b+4*k+2)^key;
  if((!x)!=(!qx)||(!y)!=(!qy)||qx>999||qy>999||(pocket==1&&(qx>1||qy>1)))return false;
  if(pocket==1)for(unsigned z=0;z<k;z++)if((x&&rd16(a+4*z)==x)||(y&&rd16(b+4*z)==y))return false;
 }
 for(;;){
  while(i<n&&(!rd16(a+4*i)||xgl_ee_shared(pocket,rd16(a+4*i))))i++;
  while(j<n&&(!rd16(b+4*j)||xgl_ee_shared(pocket,rd16(b+4*j))))j++;
  if(i==n||j==n)return i==n&&j==n;
  if(memcmp(a+4*i,b+4*j,4))return false;i++;j++;
 }
}
/* Exact empty EE record observed after genuine Save: cached BoxPokemon
 * hpLost=10, MAIL_NONE, all other bytes zero. Native LoadPlayerParty derives
 * hpLost=maxHP-hp, so this inactive record can have 0 in the live alias only.
 * Intentional native Flash and saved-block bytes remain untouched. */
static bool xgl_ee_stale_empty(const uint8_t *p){
 for(unsigned i=0;i<100;i++)if(p[i]!=(i==30?10:i==85?255:0))return false;
 return true;
}
static bool xgl_ee_party_alias(const uint8_t*a,const uint8_t*b,uint8_t*mask,const uint8_t*ap,const uint8_t*bp){
 const unsigned po=0x31b64,oldn=rd32(ap),newn=rd32(bp);
 uint8_t lo[600],ln[600];
 if(oldn<1||oldn>6||newn<1||newn>6)return false;
 memcpy(lo,ap+4,sizeof lo);memcpy(ln,bp+4,sizeof ln);
 for(unsigned i=oldn;i<6;i++){
  unsigned j=i*100;
  if(xgl_ee_stale_empty(ap+4+j)&&a[po+j+30]==0){
   lo[j+30]=0;
   if(i>=newn&&xgl_ee_stale_empty(bp+4+j))ln[j+30]=0;
  }
 }
 return xgl_mirror(a,b,mask,0x02000000u+po,lo,ln,sizeof lo);
}
static bool xgl_ee_guard(const uint8_t*a,const uint8_t*b,size_t n){
 static const unsigned l[14]={3884,3968,3968,3968,3664,3968,3968,3968,3968,3968,3968,3968,3968,2400};
 if(n!=XGL_N||memcmp(a+XGL_EW,b+XGL_EW,XGL_IW)||memcmp(a+XGL_FA+XGL_FLASH,b+XGL_FA+XGL_FLASH,240u*160u*3u))return false;
 if(rd32(a+XGL_EW+0x66d0)!=0x08191119u||rd32(a+XGL_EW+0x66d4)!=0x08193c89u)return false;
 const uint8_t*f=a+XGL_FA,*g=b+XGL_FA;unsigned as[14],bs[14],ag,bg;
 if(!xgl_bank(f,l,0x08012025u,as,&ag)||!xgl_bank(g,l,0x08012025u,bs,&bg)||ag!=bg||memcmp(as,bs,sizeof as))return false;
 const uint8_t*ap=f+as[1]+0x234,*bp=g+bs[1]+0x234;if(rd32(ap)<1||rd32(ap)>6||rd32(bp)<1||rd32(bp)>6)return false;
 unsigned s1=rd32(a+XGL_EW+0x51d4),s2=rd32(a+XGL_EW+0x51d0),pc=rd32(a+XGL_EW+0x51d8);
 if(!xgl_span(s1,0x848)||!xgl_span(s2,0xae)||!xgl_span(pc,34144))return false;
 uint8_t*rm=calloc(XGL_EW,1),*fm=calloc(XGL_FLASH,1),*pa=malloc(34144),*pb=malloc(34144);bool ok=false;
 if(!rm||!fm||!pa||!pb)goto done;
 if(!xgl_mirror(a,b,rm,s1+0x234,ap,bp,604)||!xgl_mirror(a,b,rm,0x02031b54,ap,bp,1)||!xgl_ee_party_alias(a,b,rm,ap,bp))goto done;
 memset(fm+as[1]+0x234,1,604);
 unsigned cursor=0,end=33604;
 for(unsigned i=5;i<14;i++){memcpy(pa+cursor,f+as[i],l[i]);memcpy(pb+cursor,g+bs[i],l[i]);unsigned lo=cursor<4?4:cursor,hi=cursor+l[i]<end?cursor+l[i]:end;if(lo<hi)memset(fm+as[i]+lo-cursor,1,hi-lo);cursor+=l[i];}
 if(cursor!=34144||memcmp(pa,pb,4)||memcmp(pa+end,pb+end,34144-end)||!xgl_mirror(a,b,rm,pc,pa,pb,34144))goto done;
 const unsigned pockets[5][3]={{0x560,30,0},{0x5d8,30,4},{0x650,16,1},{0x690,64,2},{0x790,46,3}};
 unsigned key=rd16(f+as[0]+0xac),live=rd16(a+s2-0x02000000u+0xac);
 if(key!=rd16(g+bs[0]+0xac))goto done;
 for(unsigned i=0;i<5;i++){
  unsigned off=pockets[i][0],count=pockets[i][1],pid=pockets[i][2],bytes=count*4,addr=s1+off;
  if(rd32(a+0x6b84+8*pid)!=addr||a[0x6b88+8*pid]!=count)goto done;
  const uint8_t*o=f+as[1]+off,*q=g+bs[1]+off;uint8_t lo[256],ln[256];
  if(bytes>sizeof lo||!xgl_ee_rows(o,q,count,key,i))goto done;
  memcpy(lo,o,bytes);memcpy(ln,q,bytes);
  for(unsigned j=0;j<count;j++){unsigned x=rd16(o+4*j+2)^key^live,y=rd16(q+4*j+2)^key^live;lo[4*j+2]=x;lo[4*j+3]=x>>8;ln[4*j+2]=y;ln[4*j+3]=y>>8;}
  if(!xgl_mirror(a,b,rm,addr,lo,ln,bytes))goto done;
  memset(fm+as[1]+off,1,bytes);
 }
 for(unsigned i=0;i<14;i++)fm[as[i]+0xff6]=fm[as[i]+0xff7]=1;
 for(unsigned i=0;i<XGL_EW;i++)if(a[i]!=b[i]&&!rm[i])goto done;
 for(unsigned i=0;i<XGL_FLASH;i++)if(f[i]!=g[i]&&!fm[i])goto done;
 ok=true;
done:free(rm);free(fm);free(pa);free(pb);return ok;
}
static bool xgl_guard(unsigned world,const uint8_t*a,const uint8_t*b,size_t n){
 if(world==2)return xgl_ee_guard(a,b,n);
 if(n!=XGL_N||(world!=1&&world!=4&&world!=5)||memcmp(a+XGL_EW,b+XGL_EW,XGL_IW)||memcmp(a+XGL_FA+XGL_FLASH,b+XGL_FA+XGL_FLASH,240u*160u*3u))return false;
 if(rd32(a+XGL_EW+0x30f0)!=0x08056535u||rd32(a+XGL_EW+0x30f4)!=0x080565b5u)return false;
 const unsigned*l=world==4?xgl_ub:world==5?xgl_od:xgl_regular;unsigned sig=world==4?0x01121999:0x08012025;
 const uint8_t*f=a+XGL_FA,*g=b+XGL_FA;unsigned as[14],bs[14],ag,bg;
 if(!xgl_bank(f,l,sig,as,&ag)||!xgl_bank(g,l,sig,bs,&bg)||ag!=bg||memcmp(as,bs,sizeof as))return false;
 const uint8_t*ap=f+as[1]+0x34,*bp=g+bs[1]+0x34;if(rd32(ap)<1||rd32(ap)>6||rd32(bp)<1||rd32(bp)>6)return false;
 uint8_t*rm=calloc(XGL_EW,1),*fm=calloc(XGL_FLASH,1),*pa=malloc(33744),*pb=malloc(33744),*old=malloc(1800),*next=malloc(1800),*liveold=malloc(1800),*livenext=malloc(1800);bool ok=false;
 if(!rm||!fm||!pa||!pb||!old||!next||!liveold||!livenext)goto done;
 unsigned s1=rd32(a+XGL_EW+0x5008),s2=rd32(a+XGL_EW+0x500c),pc=rd32(a+XGL_EW+0x5010);
 if(!xgl_span(s1,0x3d68)||!xgl_span(s2,0xf24)||!xgl_span(pc,33744))goto done;
 if(!xgl_mirror(a,b,rm,s1+0x34,ap,bp,604)||!xgl_mirror(a,b,rm,0x02024029,ap,bp,1)||!xgl_mirror(a,b,rm,0x02024284,ap+4,bp+4,600))goto done;
 memset(fm+as[1]+0x34,1,604);
 if(!xgl_pc(f,as,l,pa)||!xgl_pc(g,bs,l,pb)||!xgl_mirror(a,b,rm,pc,pa,pb,33744))goto done;
 unsigned end=4+420*(world==4?58:80),cursor=0;
 if(memcmp(pa,pb,4)||memcmp(pa+end,pb+end,33744-end))goto done;
 for(unsigned i=5;i<14;i++){unsigned lo=cursor<4?4:cursor,hi=cursor+l[i]<end?cursor+l[i]:end;if(lo<hi)memset(fm+as[i]+lo-cursor,1,hi-lo);cursor+=l[i];}
 struct XglPocket ps[5];unsigned key=0,livekey=0,ext[0x2ea4],extn=0;
 if(world==1){
  struct XglPocket q[5]={{s1+0x310,42,1,0x310,13,0},{s1+0x3b8,30,1,0x3b8,0,0},{s1+0x430,13,1,0x430,4,0},{s1+0x464,58,1,0x464,305,0},{s1+0x54c,43,1,0x54c,0,0}};memcpy(ps,q,sizeof ps);
  key=rd16(f+as[0]+0xf20);if(key!=rd16(g+bs[0]+0xf20))goto done;livekey=rd16(a+s2-0x02000000u+0xf20);
 }else if(world==4){
  struct XglPocket q[5]={{0x0203bb20,450,0,0,13,0},{0x0203c228,75,0,0,0,0},{0x0203c354,50,0,0,0,0},{0x0203c41c,128,0,0,0,0},{0x0203c61c,75,0,0,0,0}};memcpy(ps,q,sizeof ps);
  const unsigned tail[3][3]={{0,0xf24,0xff0},{4,0xd98,0xff0},{13,0x450,0xff0}};
  for(unsigned i=0;i<3;i++)for(unsigned j=tail[i][1];j<tail[i][2];j++)ext[extn++]=as[tail[i][0]]+j;
  for(unsigned i=30;i<32;i++)for(unsigned j=0;j<0xff0;j++)ext[extn++]=i*4096+j;
  if(extn!=0x2ea4)goto done;
 }else{
  struct XglPocket q[5]={{0,400,13,0x95c,0,0},{0,60,13,0x7fc,0,0},{0,28,13,0x8ec,0,0},{0,128,1,0x310,297,307},{0,67,1,0x510,0,0}};
  memcpy(ps,q,sizeof ps);
  for(unsigned i=0;i<5;i++){ps[i].addr=rd32(a+0x3988c+8*i);if(rd32(a+0x39890+8*i)!=ps[i].count||rd32(b+0x3988c+8*i)!=ps[i].addr||rd32(b+0x39890+8*i)!=ps[i].count)goto done;}
 }
 bool has_case=false,has_tm=false;
 for(unsigned i=0;i<5;i++){
  struct XglPocket*p=ps+i;unsigned bytes=p->count*4;
  if(bytes>1800)goto done;
  for(unsigned j=0;j<bytes;j++){
   unsigned off=world==4?ext[p->addr-0x0203b174u+j]:as[p->section]+p->off+j;
   if(off>=XGL_FLASH)goto done;old[j]=f[off];next[j]=g[off];fm[off]=1;
  }
  if(!xgl_rows(old,next,p->count,key,p,world==5&&i==3,i==1,&has_case,&has_tm))goto done;
  memcpy(liveold,old,bytes);memcpy(livenext,next,bytes);
  if(world==1)for(unsigned j=0;j<p->count;j++){unsigned x=rd16(old+4*j+2)^key^livekey,y=rd16(next+4*j+2)^key^livekey;liveold[4*j+2]=x;liveold[4*j+3]=x>>8;livenext[4*j+2]=y;livenext[4*j+3]=y>>8;}
  if(!xgl_mirror(a,b,rm,p->addr,liveold,livenext,bytes))goto done;
 }
 if(has_tm&&!has_case)goto done;
 for(unsigned i=0;i<14;i++){fm[as[i]+0xff6]=fm[as[i]+0xff7]=1;}
 for(unsigned i=0;i<XGL_EW;i++)if(a[i]!=b[i]&&!rm[i])goto done;
 for(unsigned i=0;i<XGL_FLASH;i++)if(f[i]!=g[i]&&!fm[i])goto done;
 ok=true;
done:free(rm);free(fm);free(pa);free(pb);free(old);free(next);free(liveold);free(livenext);return ok;
}
#endif
