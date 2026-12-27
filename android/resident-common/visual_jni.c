#include "xgba_visual_api.h"
#include <jni.h>
static void error(JNIEnv*e,const char*message){
 if(!(*e)->ExceptionCheck(e)){jclass cls=(*e)->FindClass(e,"java/lang/IllegalStateException");if(cls)(*e)->ThrowNew(e,cls,message);}
}
JNIEXPORT jint JNICALL Java_org_xgba_visual_VisualSession_expectedSize(JNIEnv*e,jclass cls,jint i,jboolean save){
 (void)e;(void)cls;return (jint)xgba_visual_input_size((unsigned)i,save);
}
JNIEXPORT jboolean JNICALL Java_org_xgba_visual_VisualSession_verifyInput(JNIEnv*e,jclass cls,jint i,jboolean save,jstring file){
 (void)cls;if(!file)return JNI_FALSE;const char*p=(*e)->GetStringUTFChars(e,file,NULL);if(!p)return JNI_FALSE;
 bool ok=xgba_visual_verify_input((unsigned)i,save,p);(*e)->ReleaseStringUTFChars(e,file,p);return ok;
}
JNIEXPORT jlong JNICALL Java_org_xgba_visual_VisualSession_openNative(JNIEnv*e,jclass cls,jobjectArray roms,jobjectArray saves){
 (void)cls;char msg[200]={0};struct XgbaVisual*s=NULL;
 jobjectArray arrays[2]={roms,saves};jstring strings[2][6]={{0}};const char*paths[2][6]={{0}};
 if(!roms||!saves||(*e)->GetArrayLength(e,roms)!=6||(*e)->GetArrayLength(e,saves)!=6)goto done;
 for(unsigned j=0;j<2;j++)for(unsigned i=0;i<6;i++){
  strings[j][i]=(*e)->GetObjectArrayElement(e,arrays[j],i);
  if(!strings[j][i])goto done;
  paths[j][i]=(*e)->GetStringUTFChars(e,strings[j][i],NULL);if(!paths[j][i])goto done;
 }
 s=xgba_visual_open(paths[0],paths[1],msg,sizeof(msg));
 done:for(unsigned j=0;j<2;j++)for(unsigned i=0;i<6;i++){
  if(paths[j][i])(*e)->ReleaseStringUTFChars(e,strings[j][i],paths[j][i]);
  if(strings[j][i])(*e)->DeleteLocalRef(e,strings[j][i]);
 }
 if(!s)error(e,*msg?msg:"Exact visual session refused");
 return (jlong)(intptr_t)s;
}
JNIEXPORT jint JNICALL Java_org_xgba_visual_VisualSession_stepNative(JNIEnv*e,jclass cls,jlong h,jint keys,jintArray pixels){
 (void)cls;if(!h||!pixels||(*e)->GetArrayLength(e,pixels)!=240*160)return -1;
 uint32_t frame[240*160];char msg[200]={0};
 int result=xgba_visual_step((struct XgbaVisual*)(intptr_t)h,(unsigned)keys,1,frame,msg,sizeof(msg));
 if(result<0){error(e,*msg?msg:"Native visual frame refused");return -1;}
 (*e)->SetIntArrayRegion(e,pixels,0,240*160,(jint*)frame);return result;
}
JNIEXPORT void JNICALL Java_org_xgba_visual_VisualSession_closeNative(JNIEnv*e,jclass cls,jlong h){
 (void)e;(void)cls;xgba_visual_close((struct XgbaVisual*)(intptr_t)h);
}
