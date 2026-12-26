#ifndef XGBA_TARDIS_FR_BAG_H
#define XGBA_TARDIS_FR_BAG_H
#include <stdbool.h>
#include <stdint.h>
static unsigned fr_bag_u16(const uint8_t *p){return p[0]|(unsigned)p[1]<<8;}
/* Reviewed R25 item IDs and native FireRed pocket capacities only. */
static const struct FrBagField {
 unsigned off, slots, ids[3]; bool keys;
} fr_fields[]={
 {0x310,42,{13,86,98},false},
 {0x3b8,30,{364,365,0},true},
 {0x464,58,{323,0,0},false},
 {0x54c,43,{139,0,0},false},
};
static int fr_bag_allowed(const struct FrBagField *f,unsigned id){
 for(int i=0;i<3;i++)if(f->ids[i]==id)return i;
 return -1;
}
static bool fr_bag_read(const struct FrBagField *f,const uint8_t *data,unsigned key,unsigned reviewed[3],unsigned rest[58],unsigned *n){
 *n=0;
 for(unsigned i=0;i<f->slots;i++){
  unsigned id=fr_bag_u16(data+4*i),q=fr_bag_u16(data+4*i+2)^key;
  if((!id)!=(!q))return false;
  if(!id)continue;
  for(unsigned j=0;j<i;j++)if(fr_bag_u16(data+4*j)==id)return false;
  int k=fr_bag_allowed(f,id);
  if(k<0){if(*n>=58)return false;rest[(*n)++]=id|(q<<16);}
  else{
   if(q>(f->keys?1:f->off==0x54c?999:99))return false;
   reviewed[k]=q;
  }
 }
 return true;
}
static bool fr_bag_projection(const uint8_t *a,const uint8_t *b,unsigned key,unsigned oldflag,unsigned newflag){
 bool tm=false,berry=false,tmcase=false,pouch=false,added_tmcase=false,added_pouch=false;
 for(unsigned i=0;i<sizeof(fr_fields)/sizeof(*fr_fields);i++){
  const struct FrBagField *f=fr_fields+i;
  unsigned old[3]={0},next[3]={0},x[58],y[58],xn,yn;
  if(!fr_bag_read(f,a+f->off,key,old,x,&xn)||!fr_bag_read(f,b+f->off,key,next,y,&yn)||xn!=yn)return false;
  for(unsigned j=0;j<xn;j++)if(x[j]!=y[j])return false;
  if(f->keys){
   if(old[0]>next[0]||old[1]>next[1])return false;
   tmcase=next[0]>0;pouch=next[1]>0;added_tmcase=next[0]>old[0];added_pouch=next[1]>old[1];
  }
  if(f->off==0x464)tm=next[0]>0;
  if(f->off==0x54c)berry=next[0]>0;
 }
 /* Unknown/local entries are preserved. Don't grant an empty container or
  * touch any flag except a necessary false-to-true Berry Pouch acquisition. */
 if((tm&&!tmcase)||(berry&&(!pouch||!(newflag&0x80)))||(added_tmcase&&!tm)||(added_pouch&&!berry))return false;
 return oldflag==newflag||((oldflag&0x80)==0&&(oldflag^newflag)==0x80&&berry&&pouch);
}
#endif
