#include "bundlecheck.h"
#include <jni.h>
JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_BundleCheck_verifySlot(JNIEnv *e,jclass cls,jint slot,jstring rom,jstring save){
    (void)cls;if(!rom||!save)return -1;
    const char *r=(*e)->GetStringUTFChars(e,rom,NULL);if(!r)return -1;
    const char *s=(*e)->GetStringUTFChars(e,save,NULL);if(!s){(*e)->ReleaseStringUTFChars(e,rom,r);return -1;}
    int result=xgba_bundle_check_slot((unsigned)slot,r,s);
    (*e)->ReleaseStringUTFChars(e,save,s);(*e)->ReleaseStringUTFChars(e,rom,r);return result;
}

JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_BundleCheck_expectedSize(
    JNIEnv *env, jclass cls, jint slot, jboolean save) {
    (void)env; (void)cls;
    const struct XgbaBundleProfile *profile = xgba_bundle_profile((unsigned)slot);
    if (!profile) return -1;
    return save ? XGBA_BUNDLE_FLASH_BYTES : (jint)profile->rom_size;
}

JNIEXPORT jint JNICALL Java_org_xgba_tardisprivate_BundleCheck_verifyInput(
    JNIEnv *env, jclass cls, jint slot, jboolean save, jstring path) {
    (void)cls;
    const struct XgbaBundleProfile *profile = xgba_bundle_profile((unsigned)slot);
    if (!profile || !path) return -1;
    const char *value = (*env)->GetStringUTFChars(env, path, NULL);
    if (!value) return -1;
    int result = xgba_bundle_check_file(value,
        save ? XGBA_BUNDLE_FLASH_BYTES : profile->rom_size,
        save ? profile->flash_sha : profile->rom_sha);
    (*env)->ReleaseStringUTFChars(env, path, value);
    return result;
}
