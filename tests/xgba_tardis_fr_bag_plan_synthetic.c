#include "../integration/mgba/xgba_tardis_fr_bag.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void row(uint8_t *p,unsigned id,unsigned q,unsigned key){
 q^=key;p[0]=id;p[1]=id>>8;p[2]=q;p[3]=q>>8;
}
int main(void){
 uint8_t a[0x700]={0},b[0x700]={0};unsigned k=0xb426;
 for(unsigned i=0;i<sizeof(fr_fields)/sizeof(*fr_fields);i++)
  for(unsigned j=0;j<fr_fields[i].slots;j++)row(a+fr_fields[i].off+4*j,0,0,k);
 row(a+0x310,17,3,k);memcpy(b,a,sizeof(a));
 row(b+0x314,86,2,k);row(b+0x318,98,1,k);row(b+0x31c,13,1,k);
 row(b+0x3b8,364,1,k);row(b+0x3bc,365,1,k);
 row(b+0x464,323,1,k);row(b+0x54c,139,2,k);
 assert(fr_bag_projection(a,b,k,0x20,0xa0));
 assert(!fr_bag_projection(a,b,k,0x20,0x20));
 assert(!fr_bag_projection(a,b,k,0x20,0xb0));
 assert(!fr_bag_projection(b,a,k,0xa0,0x20));
 row(b+0x310,17,4,k);assert(!fr_bag_projection(a,b,k,0x20,0xa0));
 row(b+0x310,17,3,k);row(b+0x320,86,1,k);assert(!fr_bag_projection(a,b,k,0x20,0xa0));
 row(b+0x320,0,1,k);assert(!fr_bag_projection(a,b,k,0x20,0xa0));
 row(b+0x320,0,0,k);row(b+0x464,0,0,k);assert(!fr_bag_projection(a,b,k,0x20,0xa0));
 puts("PASS scoped FR pocket projection, exact containers, Berry Pouch flag and rejection cases");
}
