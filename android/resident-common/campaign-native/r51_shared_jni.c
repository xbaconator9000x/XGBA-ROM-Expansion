#include "r51_shared.h"
#include <jni.h>
#include <stdlib.h>
static void fail(JNIEnv*e){if(!(*e)->ExceptionCheck(e)){jclass cls=(*e)->FindClass(e,"java/io/IOException");if(cls)(*e)->ThrowNew(e,cls,"Exact R51 native transaction refused");}}
JNIEXPORT jbyteArray JNICALL Java_org_xgba_persistence_R51SharedCheckpoint_nativeStage(JNIEnv*e,jclass cls,jint step,jbyteArray h,jbyteArray f,jbyteArray after,jbyteArray ledger){
 (void)cls;uint8_t *buf[4]={0},*out=NULL;size_t size[4]={R51_FLASH,R51_FLASH,step==2?R51_FLASH:0,step?R51_LEDGER:0};jbyteArray in[4]={h,f,after,ledger},result=NULL;
 if(step<0||step>2)goto done;
 for(unsigned i=0;i<4;i++){
  if(!in[i]||(*e)->GetArrayLength(e,in[i])!=(jsize)size[i])goto done;
  if(!size[i])continue;
  buf[i]=malloc(size[i]);if(!buf[i])goto done;(*e)->GetByteArrayRegion(e,in[i],0,(jsize)size[i],(jbyte*)buf[i]);if((*e)->ExceptionCheck(e))goto done;
 }
 out=malloc(R51_RESULT);if(!out||!xgba_r51_shared((unsigned)step,buf[0],size[0],buf[1],size[1],buf[2],size[2],buf[3],size[3],out,R51_RESULT))goto done;
 result=(*e)->NewByteArray(e,R51_RESULT);if(result)(*e)->SetByteArrayRegion(e,result,0,R51_RESULT,(jbyte*)out);
 done:for(unsigned i=0;i<4;i++)free(buf[i]);free(out);if(!result)fail(e);return result;
}
