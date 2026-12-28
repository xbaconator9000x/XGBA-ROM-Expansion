/* Independent native guard entry point, no emulator memory writes. */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "../integration/mgba/xgba_hns_joint_guard.h"
#include "../integration/mgba/xgba_three_departure_guard.h"
bool check_joint(const uint8_t*a,const uint8_t*b,size_t n){return xgba_hns_joint_guard(a,b,n);}
bool check_trainer(const uint8_t*a,const uint8_t*b,size_t n,const uint8_t*t){return xhj_identity(a,b,n,t);}
bool check_lineage(void){
 struct X3Lineage l;uint8_t a[32]={1},b[32]={2},c[32]={3},d[32]={4},e[32]={5},f[32]={6};
 unsigned prev=99;
 if(!x3_initial(&l,6,1,16,a))return false;
 if(x3_publish(&l,7,1,16,a,b)||x3_validate(&l,7,1,16,a,14u|(23u<<16),b,c,&prev))return false;
 if(!x3_register_cold(&l,7,14u|(23u<<16),b,c)||!x3_register_cold(&l,3,25u|(14u<<16),d,e))return false;
 if(x3_validate(&l,7,1,16,a,14u|(23u<<16),b,d,&prev))return false;
 if(!x3_validate(&l,7,1,16,a,14u|(23u<<16),b,c,&prev)||prev)return false;
 if(x3_validate(&l,7,1,16,a,x3_scratch(7,6),b,c,&prev))return false;
 if(!x3_publish(&l,7,1,16,a,b)||x3_publish(&l,3,1,17,b,c))return false;
 if(!x3_freeze(&l,6,7,1,x3_scratch(6,7),d,e))return false;
 if(!x3_saved(&l,7,2,17,b,c))return false;
 if(!x3_validate(&l,3,2,18,c,25u|(14u<<16),d,e,&prev)||prev)return false;
 if(!x3_publish(&l,3,2,18,c,d)||!x3_freeze(&l,7,3,2,x3_scratch(7,3),e,f))return false;
 /* Current active is GG, prior RR departed towards H&S, not GG. */
 if(!x3_validate(&l,6,3,19,d,x3_scratch(6,7),d,e,&prev)||prev!=7)return false;
 if(x3_validate(&l,6,3,19,d,x3_scratch(6,3),d,e,&prev)||
    x3_validate(&l,6,3,18,d,x3_scratch(6,7),d,e,&prev)||
    x3_validate(&l,6,3,19,c,x3_scratch(6,7),d,e,&prev)||
    x3_validate(&l,6,3,19,d,x3_scratch(6,7),e,e,&prev)||
    x3_validate(&l,6,3,19,d,x3_scratch(6,7),d,f,&prev))return false;
 if(!x3_publish(&l,6,3,19,d,e)||!x3_freeze(&l,3,6,3,x3_scratch(3,6),a,b))return false;
 if(!x3_validate(&l,7,4,20,e,x3_scratch(7,3),e,f,&prev)||prev!=3)return false;
 return !x3_freeze(&l,3,6,3,x3_scratch(3,6),a,b)&&!x3_saved(&l,3,4,20,e,f);
}
