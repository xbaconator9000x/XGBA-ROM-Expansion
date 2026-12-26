#define _POSIX_C_SOURCE 200809L
#include "bundlecheck.h"
#include <stdio.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
static const struct XgbaBundleProfile profiles[] = {
#include "profile.inc"
};
const struct XgbaBundleProfile *xgba_bundle_profile(unsigned slot) {
    return slot>=1 && slot<=7 ? profiles+slot-1 : NULL;
}
static int digit(char c) {return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
int xgba_bundle_check_file(const char *path,size_t n,const char *sha) {
    if(!path||!*path||!sha||strlen(sha)!=64||!n||n>(32u<<20))return -1;
    uint8_t expected[32];
    for(size_t i=0;i<32;i++){int hi=digit(sha[i*2]),lo=digit(sha[i*2+1]);if(hi<0||lo<0)return -1;expected[i]=(hi<<4)|lo;}
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NONBLOCK|O_NOFOLLOW);if(fd<0)return -2;
    struct stat st;
    if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<0||(uintmax_t)st.st_size!=n){close(fd);return -2;}
    FILE *f=fdopen(fd,"rb");if(!f){close(fd);return -2;}
    int status=-2; uint8_t *data=NULL;
    {
        data=malloc(n);if(data&&fread(data,1,n,f)==n&&fgetc(f)==EOF&&!ferror(f)){
            uint8_t actual[32];XgbaProviderSha256(data,n,actual);status=memcmp(expected,actual,32)?-3:0;
        }
    }
    free(data);if(fclose(f))return -2;return status;
}
int xgba_bundle_check_slot(unsigned slot,const char *rom,const char *flash){
    const struct XgbaBundleProfile *p=xgba_bundle_profile(slot);if(!p)return -1;
    int r=xgba_bundle_check_file(rom,p->rom_size,p->rom_sha);return r?r:xgba_bundle_check_file(flash,XGBA_BUNDLE_FLASH_BYTES,p->flash_sha);
}
int xgba_bundle_check_all(const char *const roms[7],const char *const saves[7],unsigned *failed_slot){
    if(failed_slot)*failed_slot=0;if(!roms||!saves)return -1;
    for(unsigned i=0;i<7;i++){
        int r=xgba_bundle_check_slot(i+1,roms[i],saves[i]);if(r){if(failed_slot)*failed_slot=i+1;return r;}
    }
    return 0;
}
