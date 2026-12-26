#include "bundlecheck.h"
#include <jni.h>
JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_BundleCheck_verifySlot(JNIEnv *e,jclass cls,jint slot,jstring rom,jstring save){
    (void)cls;if(!rom||!save)return -1;
    const char *r=(*e)->GetStringUTFChars(e,rom,NULL);if(!r)return -1;
    const char *s=(*e)->GetStringUTFChars(e,save,NULL);if(!s){(*e)->ReleaseStringUTFChars(e,rom,r);return -1;}
    int result=xgba_bundle_check_slot((unsigned)slot,r,s);
    (*e)->ReleaseStringUTFChars(e,save,s);(*e)->ReleaseStringUTFChars(e,rom,r);return result;
}
