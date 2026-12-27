#include "private_runtime.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define M 0x0203f900u
static uint32_t pix[PRIVATE_PIXELS];
#define REQUIRE(x) do{if(!(x)){fprintf(stderr,"failed line %d\n",__LINE__);return 1;}}while(0)
static int frame(Journey*j,unsigned key,unsigned n){int world=-1;char err[256];while(n--){world=journey_frame(j,key,pix,err,sizeof(err));if(world<0){fprintf(stderr,"%s\n",err);break;}}return world;}
int main(int argc,char **argv){
 if(argc!=3)return 2;char error[256];
 REQUIRE(journey_verify_input(0,argv[1])); REQUIRE(journey_verify_input(1,argv[2]));
 REQUIRE(!journey_verify_input(0,argv[2])); REQUIRE(!journey_verify_input(1,argv[1])); REQUIRE(!journey_verify_input(4,argv[1]));
 REQUIRE(!journey_open(argv[2],argv[1],"","",error,sizeof(error)));
 Journey*j=journey_open(argv[1],argv[2],"","",error,sizeof(error));REQUIRE(j);
 REQUIRE(frame(j,0,120)==0);REQUIRE(journey_read(j,M+4)==1);
 REQUIRE(frame(j,2,3)==0);REQUIRE(frame(j,0,12)==0);REQUIRE(journey_read(j,M+12)==1);
 REQUIRE(frame(j,1,3)==1);REQUIRE(frame(j,0,120)==1);REQUIRE(journey_read(j,M+4)==1);
 REQUIRE(frame(j,2,3)==1);REQUIRE(frame(j,0,12)==1);REQUIRE(journey_read(j,M+12)==1);
 REQUIRE(frame(j,1,3)==0);REQUIRE(frame(j,0,12)==0);REQUIRE(frame(j,0x100,3)==0);REQUIRE(frame(j,0,12)==0);REQUIRE(journey_read(j,M+24)==1);
 REQUIRE(frame(j,1,3)==1);REQUIRE(frame(j,0,12)==1);
 REQUIRE(frame(j,1,3)==0);REQUIRE(frame(j,0,12)==0);
 REQUIRE(journey_read(j,M+24)==1);journey_close(j);
 puts("PASS_PRIVATE_HOST_TWO_NATIVE_ROUNDTRIPS_WRONG_ROM_REFUSED");return 0;
}
