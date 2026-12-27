package org.xgba.tardisprivate;

/** Native input gate for the exact seven-world resident coordinator proof.
 * Supply app-private copies of owner-selected documents, not content:// URIs.
 * This is preflight only: it does not start a game or arm guest travel.
 */
public final class BundleCheck {
    static { System.loadLibrary("xgba_bundlecheck"); }
    private BundleCheck() {}
    public static final int FIRERED=1, EMERALD=2, GHOST_GREY=3, UNBOUND=4,
                            ODYSSEY=5, RADICAL_RED=6, HEART_SOUL=7;
    public static final int OK=0, INVALID=-1, FILE_OR_SIZE=-2, WRONG_SHA=-3;
    public static native int verifySlot(int slot, String romPath, String flashPath);
    public static native int expectedSize(int slot, boolean save);
    public static native int verifyInput(int slot, boolean save, String path);
    /** Returns a slot number (1–7) on rejection, 0 if all seven match, or
     * INVALID if the array shape itself is wrong. The order is native route ID.
     * Recheck at actual mount to avoid time-of-check/time-of-use mismatch. */
    public static int verifyBundle(String[] roms, String[] saves) {
        if(roms==null || saves==null || roms.length!=7 || saves.length!=7) return INVALID;
        for(int i=0;i<7;i++) if(verifySlot(i+1,roms[i],saves[i])!=OK) return i+1;
        return OK;
    }
}
