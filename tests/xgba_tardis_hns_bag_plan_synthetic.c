/* Host-only deterministic verifier: no ROM, no save, no emulator. */
#include "../integration/mgba/xgba_tardis_hns_bag.h"
#include <assert.h>
#include <stdio.h>
static void row(uint8_t *p,unsigned id,unsigned q,unsigned key){
 q^=key;p[0]=id;p[1]=id>>8;p[2]=q;p[3]=q>>8;
}
int main(void){
 unsigned k=0xeb39;uint8_t a[16],b[16];
 row(a,114,2,k);row(a+4,214,1,k);row(a+8,0,0,k);row(a+12,0,0,k);
 row(b,114,1,k);row(b+4,214,1,k);row(b+8,0,0,k);row(b+12,0,0,k);
 assert(hns_bag_decrease(a,b,4,k,114));
 row(b,214,1,k);row(b+4,0,0,k);assert(hns_bag_decrease(a,b,4,k,114));
 row(b,214,2,k);assert(!hns_bag_decrease(a,b,4,k,114));
 row(b,114,3,k);row(b+4,214,1,k);assert(!hns_bag_decrease(a,b,4,k,114));
 row(b,114,1,k);row(b+4,214,1,k);row(b+8,114,1,k);assert(!hns_bag_decrease(a,b,4,k,114));
 row(b+8,555,1,k);assert(!hns_bag_decrease(a,b,4,k,114));
 row(b+8,0,1,k);assert(!hns_bag_decrease(a,b,4,k,114));
 row(b+8,0,0,k);row(a+8,214,1,k);assert(!hns_bag_decrease(a,b,4,k,114));
 puts("PASS H&S scoped encrypted bag decrease, compaction and rejection cases");
}
