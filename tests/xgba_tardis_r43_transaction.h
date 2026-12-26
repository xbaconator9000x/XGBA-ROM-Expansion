#ifndef XGBA_R43_TRANSACTION_H
#define XGBA_R43_TRANSACTION_H
#include <stdbool.h>
enum R43Publish {R43_PUBLISH_FAILED,R43_PUBLISH_DURABLE,R43_PUBLISH_UNSYNCED};
enum R43Commit {R43_PRECHECK_FAILED,R43_RESTORED,R43_ROLLBACK_FAILED,R43_COMMITTED,R43_PUBLISHED_UNSYNCED};
struct R43Ops {
 bool (*ready)(void *);
 bool (*verify)(void *,bool forward);
 bool (*flash)(void *,bool forward);
 bool (*ram)(void *,bool forward);
 enum R43Publish (*publish)(void *);
};
/* Publish only after all native state matches. Never roll back if rename already
 * succeeded: the new canonical ledger may be durable even if fsync failed. */
static enum R43Commit r43_transaction(const struct R43Ops *ops,void *ctx){
 if(!ops||!ops->ready||!ops->verify||!ops->flash||!ops->ram||!ops->publish||!ops->ready(ctx)||!ops->verify(ctx,false))return R43_PRECHECK_FAILED;
 if(ops->flash(ctx,true)&&ops->ram(ctx,true)&&ops->verify(ctx,true)){
  enum R43Publish result=ops->publish(ctx);
  if(result==R43_PUBLISH_DURABLE)return R43_COMMITTED;
  if(result==R43_PUBLISH_UNSYNCED)return R43_PUBLISHED_UNSYNCED;
 }
 /* Even a false restore/write result may have caused partial writes. Attempt
  * both recoveries independently and then independently read back all state. */
 bool f=ops->flash(ctx,false),r=ops->ram(ctx,false),v=ops->verify(ctx,false);
 return f&&r&&v?R43_RESTORED:R43_ROLLBACK_FAILED;
}
#endif
