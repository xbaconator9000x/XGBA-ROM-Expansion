#include "route_probe.h"
#include <jni.h>
#include <stdint.h>
#include <stdlib.h>
JNIEXPORT jstring JNICALL Java_org_xgba_tardisdiagnostic_MainActivity_nativeRun(
    JNIEnv *env,jclass clazz,jbyteArray aa,jbyteArray bb,jstring file,jintArray src,jintArray dst){
    (void)clazz;
    const char *message="Invalid diagnostic inputs";
    jbyte *a=NULL,*b=NULL;const char *path=NULL;uint32_t *s=NULL,*d=NULL;char err[256];
    if(!aa||!bb||!file||!src||!dst)goto done;
    jsize an=(*env)->GetArrayLength(env,aa),bn=(*env)->GetArrayLength(env,bb);
    if(an<192||bn<192||an>2*1024*1024||bn>2*1024*1024||
       (*env)->GetArrayLength(env,src)!=TARDIS_LCD_PIXELS||(*env)->GetArrayLength(env,dst)!=TARDIS_LCD_PIXELS)goto done;
    a=(*env)->GetByteArrayElements(env,aa,NULL);b=(*env)->GetByteArrayElements(env,bb,NULL);
    path=(*env)->GetStringUTFChars(env,file,NULL);
    s=calloc(TARDIS_LCD_PIXELS,sizeof(uint32_t));d=calloc(TARDIS_LCD_PIXELS,sizeof(uint32_t));
    if(!a||!b||!path||!s||!d){message="Unable to allocate native diagnostic data";goto done;}
    if(!XgbaAndroidRouteProbe((const uint8_t*)a,(size_t)an,(const uint8_t*)b,(size_t)bn,path,s,d,err,sizeof(err))){
        message=err;goto done;
    }
    (*env)->SetIntArrayRegion(env,src,0,TARDIS_LCD_PIXELS,(const jint*)s);
    (*env)->SetIntArrayRegion(env,dst,0,TARDIS_LCD_PIXELS,(const jint*)d);
    message="PASS_TARDIS_NATIVE_SYNTHETIC_MMIO_SIDECAR_INPUT_ROUNDTRIP";
done:
    if(a)(*env)->ReleaseByteArrayElements(env,aa,a,JNI_ABORT);
    if(b)(*env)->ReleaseByteArrayElements(env,bb,b,JNI_ABORT);
    if(path)(*env)->ReleaseStringUTFChars(env,file,path);
    free(s);free(d);
    if((*env)->ExceptionCheck(env))return NULL;
    return (*env)->NewStringUTF(env,message);
}
