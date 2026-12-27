#include "xgba_visual_api.h"
#include <jni.h>
#include <stdlib.h>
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

/* Metadata-only status; snapshot is internal to a future canonical owner.
 * No JNI mutation, acknowledgement or raw address operation is exposed. */
JNIEXPORT jlongArray JNICALL Java_org_xgba_visual_VisualSession_pcEventNative(JNIEnv*e,jclass cls,jlong h){
 (void)cls;struct XgbaPcEvent x={0};
 if(!xgba_visual_pc_event((struct XgbaVisual*)(intptr_t)h,&x)){error(e,"Invalid resident PC session");return NULL;}
 jlong a[6]={x.state,x.route,x.profile,(jlong)x.generation,x.token,x.magic};
 jlongArray out=(*e)->NewLongArray(e,6);if(out)(*e)->SetLongArrayRegion(e,out,0,6,a);return out;
}
JNIEXPORT jbyteArray JNICALL Java_org_xgba_visual_VisualSession_pcSnapshotNative(JNIEnv*e,jclass cls,jlong h,jlongArray event){
 (void)cls;
 if(!event||(*e)->GetArrayLength(e,event)!=6){error(e,"Invalid PC handoff identity");return NULL;}
 jlong a[6];(*e)->GetLongArrayRegion(e,event,0,6,a);
 if((*e)->ExceptionCheck(e))return NULL;
 if(a[0]!=XGBA_PC_READY||a[1]<1||a[1]>7||a[2]<1||a[2]>3||a[3]<=0||
    a[4]<0||a[4]>65535||a[5]<0||a[5]>65535){error(e,"Invalid PC handoff identity");return NULL;}
 struct XgbaPcEvent x={(unsigned)a[0],(unsigned)a[1],(unsigned)a[2],(uint64_t)a[3],(uint16_t)a[4],(uint16_t)a[5]};
 uint8_t *data=malloc(XGBA_PC_SNAPSHOT_BYTES);
 if(!data){error(e,"Cannot allocate private PC snapshot");return NULL;}
 if(!xgba_visual_pc_snapshot((struct XgbaVisual*)(intptr_t)h,&x,data,XGBA_PC_SNAPSHOT_BYTES)){
  free(data);error(e,"PC handoff no longer matches paused native state");return NULL;
 }
 jbyteArray out=(*e)->NewByteArray(e,XGBA_PC_SNAPSHOT_BYTES);
 if(out)(*e)->SetByteArrayRegion(e,out,0,XGBA_PC_SNAPSHOT_BYTES,(const jbyte*)data);
 free(data);return out;
}
