#include "private_runtime.h"
#include <jni.h>
#include <stdlib.h>
#include <stdint.h>
JNIEXPORT jlong JNICALL Java_org_xgba_tardisprivate_MainActivity_nativeOpen(JNIEnv *e,jclass cls,jstring a,jstring b,jstring c,jstring d){
 (void)cls;const char *p[4]={0};jstring args[]={a,b,c,d};char err[200]={0};Journey *j=NULL;
 for(int i=0;i<4;i++){if(!args[i])goto done;p[i]=(*e)->GetStringUTFChars(e,args[i],NULL);if(!p[i])goto done;}
 j=journey_open(p[0],p[1],p[2],p[3],err,sizeof(err));
 done:for(int i=0;i<4;i++)if(p[i])(*e)->ReleaseStringUTFChars(e,args[i],p[i]);
 if(!j&&!(*e)->ExceptionCheck(e)){jclass ex=(*e)->FindClass(e,"java/lang/IllegalArgumentException");if(ex)(*e)->ThrowNew(e,ex,*err?err:"Native input unavailable");}
 return (jlong)(intptr_t)j;
}
JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_MainActivity_nativeFrame(JNIEnv *e,jclass cls,jlong h,jint keys,jintArray a){
 (void)cls;if(!h||!a||(*e)->GetArrayLength(e,a)!=PRIVATE_PIXELS)return -1;
 uint32_t out[PRIVATE_PIXELS];char err[200]={0};int w=journey_frame((Journey*)(intptr_t)h,(unsigned)keys,out,err,sizeof(err));
 if(w>=0)(*e)->SetIntArrayRegion(e,a,0,PRIVATE_PIXELS,(jint*)out);
 else if(*err){jclass ex=(*e)->FindClass(e,"java/lang/IllegalStateException");if(ex)(*e)->ThrowNew(e,ex,err);}
 return w;
}
JNIEXPORT void JNICALL Java_org_xgba_tardisprivate_MainActivity_nativeClose(JNIEnv *e,jclass cls,jlong h){(void)e;(void)cls;journey_close((Journey*)(intptr_t)h);}

JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_MainActivity_nativeVerifyInput(JNIEnv *e,jclass cls,jint slot,jstring path){
 (void)cls;if(!path)return -1;const char *p=(*e)->GetStringUTFChars(e,path,NULL);if(!p)return -1;
 int ok=journey_verify_input((unsigned)slot,p);
 (*e)->ReleaseStringUTFChars(e,path,p);return ok?0:-1;
}
