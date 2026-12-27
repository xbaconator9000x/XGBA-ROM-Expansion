package org.xgba.visual;

/** In-process exact six-world visual pilot. One worker thread owns lifecycle.
 * File paths refer to verified app-private copies. Never supply raw URI paths.
 * No shared party/bag and no exported saves. */
public final class VisualSession implements AutoCloseable {
    static { System.loadLibrary("xgba_visual"); }
    public static final int[] ROUTE_ORDER = {7,1,2,3,4,5};
    public static final int PIXELS=240*160;
    public static native int expectedSize(int index, boolean save);
    public static native boolean verifyInput(int index, boolean save, String file);
    private static native long openNative(String[] roms, String[] saves);
    private static native int stepNative(long session,int keys,int[] argb);
    private static native void closeNative(long session);
    private final Thread owner=Thread.currentThread();
    private long handle;
    public VisualSession(String[] roms,String[] saves) {
        if(roms==null||saves==null||roms.length!=6||saves.length!=6)
            throw new IllegalArgumentException("Six exact ROM and Flash pairs required");
        handle=openNative(roms.clone(),saves.clone());
        if(handle==0)throw new IllegalStateException("Native visual session refused");
    }
    private void checkThread(){if(Thread.currentThread()!=owner)throw new IllegalStateException("Use the native owner worker");}
    public int step(int keys,int[] argb){
        checkThread();if(handle==0||keys<0||keys>1023||argb==null||argb.length!=PIXELS)
            throw new IllegalArgumentException("Invalid frame request");
        return stepNative(handle,keys,argb);
    }
    @Override public void close(){checkThread();if(handle!=0){closeNative(handle);handle=0;}}
}
