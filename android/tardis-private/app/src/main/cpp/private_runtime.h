#ifndef PRIVATE_RUNTIME_H
#define PRIVATE_RUNTIME_H
#include <stdint.h>
#include <stddef.h>
#define PRIVATE_PIXELS (240u*160u)
typedef struct Journey Journey;
int journey_verify_input(unsigned slot,const char *path);
Journey *journey_open(const char *hrom,const char *from,const char *hsave,const char *fsave,char *error,size_t cap);
int journey_frame(Journey *j,unsigned keys,uint32_t *pixels,char *error,size_t cap);
void journey_close(Journey *j);
#ifdef PRIVATE_SYNTHETIC_TEST
uint32_t journey_read(Journey *j,uint32_t addr);
#endif
#endif
