#include "bundlecheck.h"
#include <stdio.h>
#include <string.h>
#define REQUIRE(x) do {if(!(x)){fprintf(stderr,"FAIL line %d\n",__LINE__);return 1;}} while(0)
int main(int argc,char **argv){
    if(argc!=2)return 2;
    for(unsigned i=1;i<=7;i++) {const struct XgbaBundleProfile *p=xgba_bundle_profile(i);REQUIRE(p&&p->slot==i&&strlen(p->rom_sha)==64&&strlen(p->flash_sha)==64&&p->rom_size==((i==1?16u:32u)<<20));}
    REQUIRE(!xgba_bundle_profile(0)&&!xgba_bundle_profile(8));
    const char *sha="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    REQUIRE(xgba_bundle_check_file(argv[1],3,sha)==0);
    REQUIRE(xgba_bundle_check_file(argv[1],4,sha)==-2);
    REQUIRE(xgba_bundle_check_file(argv[1],3,"ca7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")==-3);
    REQUIRE(xgba_bundle_check_slot(1,argv[1],argv[1])==-2);
    REQUIRE(xgba_bundle_check_slot(0,argv[1],argv[1])==-1);
    const char *roms[7]={argv[1]},*saves[7]={argv[1]}; unsigned slot=99;
    REQUIRE(xgba_bundle_check_all(roms,saves,&slot)==-2&&slot==1);
    puts("PASS_ANDROID_EXACT_SEVEN_PROFILE_READ_ONLY_GUARD");return 0;
}
