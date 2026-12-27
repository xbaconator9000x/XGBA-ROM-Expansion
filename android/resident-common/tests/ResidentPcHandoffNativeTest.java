package org.xgba.visual;
import java.lang.reflect.Method;
import java.lang.reflect.InvocationTargetException;
import java.util.Arrays;
/** Test-only fixture opens two real cores. Production JNI methods are invoked
 * unchanged; no Android device or second donor route is claimed. */
public final class ResidentPcHandoffNativeTest {
    static { System.loadLibrary("xgba_visual"); }
    private static native long fixtureOpen(String cart,String save);
    private static Method step,status,snapshot,close;
    private static int[] pixels=new int[240*160];
    private static Method method(String name,Class<?>...args)throws Exception{
        Method m=VisualSession.class.getDeclaredMethod(name,args);m.setAccessible(true);return m;
    }
    private static void check(boolean b){if(!b)throw new AssertionError("Native PC handoff assertion");}
    private static void drive(long handle,String seq)throws Exception{
        for(String v:seq.split(" ")){
            int keys=switch(v.charAt(0)){case 'a'->1;case 'b'->2;case 's'->8;case 'd'->128;case '-'->0;default->throw new AssertionError(v);};
            for(int i=0;i<Integer.parseInt(v.substring(1));i++)check((int)step.invoke(null,handle,keys,pixels)==3);
        }
    }
    public static void main(String[] args)throws Exception{
        step=method("stepNative",long.class,int.class,int[].class);
        status=method("pcEventNative",long.class);
        snapshot=method("pcSnapshotNative",long.class,long[].class);
        close=method("closeNative",long.class);
        long h=fixtureOpen(args[0],args[1]);check(h!=0);
        try{
            drive(h,"-900 s15 -60 a8 -140 a12 -75 a10 -155 a10 -395 b8 -100 b8 -100 b8 -120 -600");
            check(((long[])status.invoke(null,h))[0]==VisualSession.PcHandoff.IDLE);
            drive(h,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120");
            check(((long[])status.invoke(null,h))[0]==VisualSession.PcHandoff.ARMED);
            drive(h,"b8 -240");check(((long[])status.invoke(null,h))[0]==VisualSession.PcHandoff.IDLE);
            drive(h,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120");
            check(((long[])status.invoke(null,h))[0]==VisualSession.PcHandoff.ARMED);
            drive(h,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 -120");
            long[] event=(long[])status.invoke(null,h);
            check(Arrays.equals(event,new long[]{3,3,3,1,0xb06f,0xc105}));
            long[] stale=event.clone();stale[3]++;
            try{snapshot.invoke(null,h,stale);throw new AssertionError("Stale accepted");}
            catch(InvocationTargetException ex){check(ex.getCause() instanceof IllegalStateException);}
            byte[] before=(byte[])snapshot.invoke(null,h,event);
            check(before.length==0x40000+0x8000+0x20000+240*160*3);
            drive(h,"a30 -120");
            check(Arrays.equals(before,(byte[])snapshot.invoke(null,h,event)));
            check(Arrays.equals(event,(long[])status.invoke(null,h)));
            // JNI copies the snapshot, so a Java buffer write cannot change native RAM.
            before[0]^=1;
            check(!Arrays.equals(before,(byte[])snapshot.invoke(null,h,event)));
            System.out.println("PASS actual native coordinator via JNI: native cancel/rearm, Box111 pending, stale refused, immutable isolated snapshot, suspended frames");
        }finally{close.invoke(null,h);}
    }
}
