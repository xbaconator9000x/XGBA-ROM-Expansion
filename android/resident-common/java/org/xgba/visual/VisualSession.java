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
    private static native long[] pcEventNative(long session);
    private static native byte[] pcSnapshotNative(long session,long[] event);
    public static final class PcHandoff {
        public static final int DISABLED=0, IDLE=1, ARMED=2, READY=3, REFUSED=4, CANCELLED=5;
        public final int state,route,profile,token,magic;
        public final long generation;
        private PcHandoff(long[] event){
            if(event==null||event.length!=6||event[0]<0||event[0]>5)throw new IllegalStateException("Invalid native PC status");
            state=(int)event[0];route=(int)event[1];profile=(int)event[2];generation=event[3];token=(int)event[4];magic=(int)event[5];
        }
        public boolean blocked(){return state==READY||state==REFUSED;}
        private long[] identity(){return new long[]{state,route,profile,generation,token,magic};}
    }
    /** Metadata only. A READY event freezes native frames pending the future shared owner. */
    public PcHandoff pcHandoff(){checkThread();if(handle==0)throw new IllegalStateException("Closed resident session");return new PcHandoff(pcEventNative(handle));}
    /** Internal future canonical owner transport (EWRAM, IWRAM, Flash, RGB). No write API. */
    byte[] snapshotForOwner(PcHandoff event){checkThread();if(handle==0||event==null||event.state!=PcHandoff.READY)throw new IllegalStateException("No ready PC handoff");return pcSnapshotNative(handle,event.identity());}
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
