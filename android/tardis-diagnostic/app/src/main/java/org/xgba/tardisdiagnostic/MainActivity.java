package org.xgba.tardisdiagnostic;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.view.Gravity;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.util.concurrent.atomic.AtomicBoolean;

/** Standalone, synthetic-only diagnostic. No proprietary ROM picker or save permissions. */
public final class MainActivity extends Activity {
    private static final String TAG="XGBA_TARDIS_DIAG";
    private static final int W=240,H=160,MAX_ROM=2*1024*1024;
    private static final long SIDE_A=0x02000100L,SIDE_B=0x02000200L;
    private static final String PASS="PASS_TARDIS_NATIVE_SYNTHETIC_MMIO_SIDECAR_INPUT_ROUNDTRIP";
    private final AtomicBoolean running=new AtomicBoolean();
    private TextView status;
    private ImageView source,destination;
    private Button run;
    static {System.loadLibrary("xgba_tardis");}
    private static native String nativeRun(byte[] a,byte[] b,String sidecar,int[] source,int[] dest);

    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView text(String s,int size){
        TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(Color.WHITE);
        v.setGravity(Gravity.CENTER);return v;
    }
    private ImageView frame(){
        ImageView v=new ImageView(this);v.setAdjustViewBounds(true);
        v.setScaleType(ImageView.ScaleType.FIT_CENTER);return v;
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        ScrollView scroll=new ScrollView(this);LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);layout.setBackgroundColor(Color.rgb(20,29,41));
        layout.setPadding(dp(14),dp(14),dp(14),dp(14));scroll.addView(layout);setContentView(scroll);
        layout.addView(text("XGBA • TARDIS diagnostic",22));
        layout.addView(text("Original synthetic ARM7 guests; no Pokémon ROM or save is included.",14));
        run=new Button(this);run.setText("Run native route test");layout.addView(run);
        status=text("Ready. Automated B refusal, A outbound, A return and R resume.",14);layout.addView(status);
        layout.addView(text("Original source after return",16));source=frame();layout.addView(source,new LinearLayout.LayoutParams(-1,dp(190)));
        layout.addView(text("Destination after return request",16));destination=frame();layout.addView(destination,new LinearLayout.LayoutParams(-1,dp(190)));
        run.setOnClickListener(v->startProbe());
        if(getIntent().getBooleanExtra("autorun",false))startProbe();
    }
    private byte[] asset(String name)throws Exception{
        try(InputStream in=getAssets().open(name);ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buf=new byte[8192];int count;
            while((count=in.read(buf))!=-1){if(out.size()+count>MAX_ROM)throw new IllegalArgumentException("Diagnostic fixture too large");out.write(buf,0,count);}
            return out.toByteArray();
        }
    }
    private File sidecar()throws Exception{
        File f=File.createTempFile("tardis-sidecar-",".bin",getCacheDir());
        try(RandomAccessFile data=new RandomAccessFile(f,"rw")){
            for(int world=0;world<2;world++){
                data.seek(world==0?SIDE_A:SIDE_B);
                for(int i=0;i<64;i++)data.write((world==0?0x31:0xa0)+i);
            }
            data.getFD().sync();
            if(data.length()!=SIDE_B+64)throw new IllegalStateException("Sparse provider length mismatch");
        } catch(Exception ex){f.delete();throw ex;}
        return f;
    }
    private void startProbe(){
        if(!running.compareAndSet(false,true))return;
        run.setEnabled(false);status.setText("Running real mGBA CPU, sidecar reads and route protocol…");
        new Thread(()->{
            File pack=null;String result;int[] s=new int[W*H],d=new int[W*H];
            try{pack=sidecar();result=nativeRun(asset("route-a.gba"),asset("route-b.gba"),pack.getPath(),s,d);}
            catch(Exception ex){result="Diagnostic failed: "+ex.getMessage();}
            finally{if(pack!=null)pack.delete();}
            final String response=result==null?"Native test returned no result":result;
            Log.i(TAG,response);
            runOnUiThread(()->{
                running.set(false);if(isFinishing()||isDestroyed())return;
                run.setEnabled(true);
                if(PASS.equals(response)){
                    status.setText("PASS · authenticated outbound and return\nSidecar SHA verified • unarmed route rejected • take-once • source resumed");
                    source.setImageBitmap(Bitmap.createBitmap(s,W,H,Bitmap.Config.ARGB_8888));
                    destination.setImageBitmap(Bitmap.createBitmap(d,W,H,Bitmap.Config.ARGB_8888));
                }else status.setText("FAIL · "+response);
            });
        },"tardis-native-diagnostic").start();
    }
}
