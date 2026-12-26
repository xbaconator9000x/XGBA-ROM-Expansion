/* Narrow reviewed R25 consumption only. No additions or unrelated item changes.
 * Quantities are encrypted with the low 16 bits of each save's key. */
#ifndef XGBA_TARDIS_HNS_BAG_H
#define XGBA_TARDIS_HNS_BAG_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
static unsigned hns_bag_u16(const uint8_t *p){return p[0]|(unsigned)p[1]<<8;}
static bool hns_bag_slot(const uint8_t *p,unsigned key,unsigned *id,unsigned *qty){
 *id=hns_bag_u16(p);*qty=hns_bag_u16(p+2)^key;
 return (!!*id)==(!!*qty);
}
static bool hns_bag_decrease(const uint8_t *a,const uint8_t *b,unsigned n,unsigned key,unsigned target){
 unsigned oldqty=0,newqty=0,other=0;
 for(unsigned j=0;j<n;j++){
  unsigned id,q;if(!hns_bag_slot(a+4*j,key,&id,&q)||q>999)return false;
  if(id==target){if(oldqty)return false;oldqty=q;}
  if(id&&id!=target){
   for(unsigned k=0;k<j;k++)if(hns_bag_u16(a+4*k)==id)return false;
   unsigned bid=0,bq=0;
   do{if(other>=n||!hns_bag_slot(b+4*other++,key,&bid,&bq)||bq>999)return false;}while(!bid||bid==target);
   if(id!=bid||q!=bq)return false;
  }
 }
 while(other<n){unsigned id,q;if(!hns_bag_slot(b+4*other++,key,&id,&q)||q>999||(id&&id!=target))return false;}
 for(unsigned j=0;j<n;j++){
  unsigned id,q;if(!hns_bag_slot(b+4*j,key,&id,&q)||q>999)return false;
  if(id==target){if(newqty)return false;newqty=q;}
 }
 return newqty<=oldqty;
}
#endif
