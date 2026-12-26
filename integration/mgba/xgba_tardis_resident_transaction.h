#ifndef XGBA_TARDIS_RESIDENT_TRANSACTION_H
#define XGBA_TARDIS_RESIDENT_TRANSACTION_H
#include <fcntl.h>
#include "xgba_tardis_r43_transaction.h"
struct R43Native {const char *candidate,*state;struct World *w;const uint8_t *prior,*next;const struct LivePlan *plan;uint8_t rtc[16];int rtc_len,dirfd;struct stat staged;uint8_t candidate_sha[32];};
static bool r43_same_candidate(const struct stat*a,const struct stat*b){return S_ISREG(a->st_mode)&&S_ISREG(b->st_mode)&&a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;}
static bool r43_candidate(struct R43Native*x,struct stat*out,uint8_t sha[32]){int fd=openat(x->dirfd,x->candidate,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return false;struct stat end;bool ok=!fstat(fd,out)&&S_ISREG(out->st_mode)&&out->st_size>0&&out->st_size<=4*1024*1024;uint8_t *data=ok?malloc((size_t)out->st_size):NULL;ok=ok&&data;size_t done=0;while(ok&&done<(size_t)out->st_size){ssize_t n=read(fd,data+done,(size_t)out->st_size-done);if(n<0&&errno==EINTR)continue;if(n<=0){ok=false;break;}done+=(size_t)n;}if(ok)ok=!fsync(fd)&&!fstat(fd,&end)&&r43_same_candidate(out,&end);if(ok)XgbaProviderSha256(data,done,sha);free(data);return close(fd)==0&&ok;}
static bool r43_ready(void *arg){struct R43Native*x=arg;return x->dirfd>=0&&x->rtc_len>=0&&x->rtc_len<=16&&r43_candidate(x,&x->staged,x->candidate_sha);}
static bool r43_verify(void *arg,bool forward){struct R43Native*x=arg;struct mCore*c=x->w->core;void *actual=NULL;size_t n=c->savedataClone(c,&actual);uint8_t rtc[16];bool ok=actual&&n==FLASH&&!memcmp(actual,forward?x->next:x->prior,FLASH)&&rtc_snapshot(x->w,rtc)==x->rtc_len&&(!x->rtc_len||!memcmp(rtc,x->rtc,x->rtc_len));free(actual);for(size_t i=0;i<x->plan->n;i++)if(c->busRead8(c,x->plan->bytes[i].addr)!=(forward?x->plan->bytes[i].after:x->plan->bytes[i].before))ok=false;return ok;}
static bool r43_flash(void *arg,bool forward){struct R43Native*x=arg;return !memcmp(x->prior,x->next,FLASH)||x->w->core->savedataRestore(x->w->core,forward?x->next:x->prior,FLASH,true);}
static bool r43_ram(void *arg,bool forward){struct R43Native*x=arg;return apply_plan(x->w->core,x->plan,forward);}
static enum R43Publish r43_publish(void *arg){struct R43Native*x=arg;struct stat st,at;uint8_t sha[32];if(!r43_candidate(x,&st,sha)||!r43_same_candidate(&st,&x->staged)||memcmp(sha,x->candidate_sha,32)||fstatat(x->dirfd,x->candidate,&at,AT_SYMLINK_NOFOLLOW)||!r43_same_candidate(&st,&at)||renameat(x->dirfd,x->candidate,x->dirfd,x->state))return R43_PUBLISH_FAILED;return fsync(x->dirfd)==0?R43_PUBLISH_DURABLE:R43_PUBLISH_UNSYNCED;}
static enum R43Commit r43_native_commit(const char *dir,const char *candidate,const char *state,struct World*w,const uint8_t*prior,const uint8_t*next,const struct LivePlan*plan){
 struct R43Native x={.candidate=candidate,.state=state,.w=w,.prior=prior,.next=next,.plan=plan,.dirfd=open(dir,O_RDONLY|O_DIRECTORY|O_NOFOLLOW)};
 x.rtc_len=rtc_snapshot(w,x.rtc);
 static const struct R43Ops ops={r43_ready,r43_verify,r43_flash,r43_ram,r43_publish};
 enum R43Commit outcome=r43_transaction(&ops,&x);
 if(x.dirfd>=0)close(x.dirfd);
 return outcome;
}
#endif
