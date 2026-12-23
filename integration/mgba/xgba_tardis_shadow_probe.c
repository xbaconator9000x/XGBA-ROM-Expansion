/* Native fixed-time screenshot comparison of TARDIS ground-shadow revision. */
#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
int main(int argc,char **argv){
 require(argc==5,"old/new exact H&S.gba copied-fixture.sav output.ppm old|new|shadowless");
 const char *old="2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5",*new="65617a74110931244140fd3b6c7e845b0fe1be7da6a85020efab9bf93c764c29",*shadowless="8ab9caf771a6d44972b182726c15cbc83e89b6d41847789e2daf4b390cd88b11";
 require(!strcmp(argv[4],"old")||!strcmp(argv[4],"new")||!strcmp(argv[4],"shadowless"),"mode");uint8_t *rom=checked(argv[1],32u<<20,!strcmp(argv[4],"old")?old:!strcmp(argv[4],"new")?new:shadowless);
 const char *flash="ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83";free(checked(argv[2],131072,flash));mColor *lcd=calloc(240*160,sizeof(mColor));require(lcd!=NULL,"LCD allocation");
 mLogSetDefaultLogger(&trip_logger);struct mCore *c=mount(rom,32u<<20,argv[2],lcd);c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
 run(c,0,1500);run(c,8,8);run(c,0,90);run(c,1,8);run(c,0,180);
 run(c,64,12);run(c,0,100);run(c,128,14);run(c,0,180);run(c,0,100);run(c,128,17);run(c,0,24);run(c,16,47);run(c,0,30);run(c,64,1);run(c,0,12);run(c,32,16);run(c,0,30);
 ppm(argv[3],lcd);c->deinit(c);free(lcd);free(rom);free(checked(argv[2],131072,flash));return 0;
}
