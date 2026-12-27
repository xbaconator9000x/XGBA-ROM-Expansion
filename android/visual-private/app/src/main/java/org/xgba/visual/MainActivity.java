package org.xgba.visual;

import android.app.Activity;
import android.content.Intent;
import android.content.ActivityNotFoundException;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.io.*;
import org.xgba.preflight.ImportFiles;

import java.util.concurrent.atomic.AtomicInteger;

/** Exact six-world visual-only local diagnostic. All region saves remain separate. */
public final class MainActivity extends Activity {
    private static final String[] REGIONS={"Heart & Soul","FireRed","Emerald Expansion","Ghost Grey","Unbound","Odyssey"};
    private static final String[] LABEL=new String[12];
    static {for(int i=0;i<6;i++){LABEL[i*2]=REGIONS[i]+" ROM";LABEL[i*2+1]=REGIONS[i]+" Flash";}}
    private File[] paths=new File[12];private Button[] pick=new Button[12];private File session;
    private Button start,stop;private TextView status,world;private ImageView screen;private LinearLayout setup,game;private ScrollView scroll;
    private final AtomicInteger keys=new AtomicInteger();private volatile boolean running,foreground;private VisualSession handle;
    private HandlerThread worker;private Handler back;private final Handler main=new Handler(Looper.getMainLooper());
    private final int[] pixels=new int[240*160];private Bitmap bitmap;private int pending=-1;private boolean busy;
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView text(String value,int size){TextView t=new TextView(this);t.setText(value);t.setTextColor(Color.WHITE);t.setTextSize(size);t.setGravity(Gravity.CENTER);return t;}
    private LinearLayout col(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);worker=new HandlerThread("native-journey");worker.start();back=new Handler(worker.getLooper());
        session=new File(getCacheDir(),"visual-journey-"+System.nanoTime());if(!session.mkdir())throw new IllegalStateException("Cannot create private session");
        LinearLayout root=col();root.setPadding(dp(12),dp(8),dp(12),dp(10));root.setBackgroundColor(Color.rgb(24,32,48));setContentView(root);
        root.addView(text("XGBA • Visual Resident",22));
        setup=col();scroll=new ScrollView(this);scroll.addView(setup);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        setup.addView(text("Choose all twelve exact prepared local R83 inputs. This is the six-world visual journey only. Regional saves remain distinct; no shared Pokémon, bag, or progress. Do not use the in-game Save menu during this visual demo: it will seal future travel. Native prewarm may take time.",14));
        for(int i=0;i<12;i++){final int n=i;pick[i]=new Button(this);pick[i].setText(LABEL[i]);pick[i].setOnClickListener(v->choose(n));setup.addView(pick[i]);}
        start=new Button(this);start.setText("Start six-world native visual journey");start.setOnClickListener(v->launch());setup.addView(start);
        status=text("Choose all six prepared ROM/Flash pairs.",14);setup.addView(status);
        game=col();root.addView(game);game.setVisibility(View.GONE);world=text("Heart & Soul",18);game.addView(world);
        screen=new ImageView(this);screen.setScaleType(ImageView.ScaleType.FIT_CENTER);screen.setAdjustViewBounds(true);
        game.addView(screen,new LinearLayout.LayoutParams(-1,dp(220)));bitmap=Bitmap.createBitmap(240,160,Bitmap.Config.ARGB_8888);screen.setImageBitmap(bitmap);
        LinearLayout row=new LinearLayout(this);row.setGravity(Gravity.CENTER);game.addView(row);
        addKey(row,"L",0x200);addKey(row,"↑",0x40);addKey(row,"R",0x100);
        row=new LinearLayout(this);row.setGravity(Gravity.CENTER);game.addView(row);addKey(row,"←",0x20);addKey(row,"↓",0x80);addKey(row,"→",0x10);addKey(row,"B",2);addKey(row,"A",1);
        row=new LinearLayout(this);row.setGravity(Gravity.CENTER);game.addView(row);addKey(row,"SELECT",4);addKey(row,"START",8);
        stop=new Button(this);stop.setText("End private session");stop.setOnClickListener(v->end());game.addView(stop);
        refresh();
    }
    private void addKey(LinearLayout row,String label,int mask){
        Button b=new Button(this);b.setText(label);b.setMinWidth(0);b.setMinimumWidth(0);row.addView(b,new LinearLayout.LayoutParams(0,dp(58),1));
        b.setOnTouchListener((v,event)->{int a=event.getActionMasked();if(a==MotionEvent.ACTION_DOWN){keys.getAndUpdate(x->x|mask);return true;}if(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL){keys.getAndUpdate(x->x&~mask);return true;}return true;});
    }
    private static int controllerMask(int code){switch(code){
        case KeyEvent.KEYCODE_DPAD_UP:return 0x40;
        case KeyEvent.KEYCODE_DPAD_DOWN:return 0x80;
        case KeyEvent.KEYCODE_DPAD_LEFT:return 0x20;
        case KeyEvent.KEYCODE_DPAD_RIGHT:return 0x10;
        case KeyEvent.KEYCODE_BUTTON_A:return 1;
        case KeyEvent.KEYCODE_BUTTON_B:return 2;
        case KeyEvent.KEYCODE_BUTTON_START:return 8;
        case KeyEvent.KEYCODE_BUTTON_SELECT:return 4;
        case KeyEvent.KEYCODE_BUTTON_L1:return 0x200;
        case KeyEvent.KEYCODE_BUTTON_R1:return 0x100;
        default:return 0;
    }}
    @Override public boolean dispatchKeyEvent(KeyEvent event){
        int mask=controllerMask(event.getKeyCode());
        if(running&&mask!=0){
            if(event.getAction()==KeyEvent.ACTION_DOWN)keys.getAndUpdate(x->x|mask);
            else if(event.getAction()==KeyEvent.ACTION_UP)keys.getAndUpdate(x->x&~mask);
            return true;
        }
        return super.dispatchKeyEvent(event);
    }
    @Override public void onWindowFocusChanged(boolean focused){super.onWindowFocusChanged(focused);if(!focused)keys.set(0);}
    private void refresh(){boolean ok=!busy;boolean ready=true;for(File f:paths)ready&=f!=null;start.setEnabled(ok&&ready);for(Button b:pick)b.setEnabled(ok);}
    private void choose(int index){if(busy||running)return;pending=index;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);try{startActivityForResult(i,100+index);}catch(ActivityNotFoundException ex){pending=-1;status.setText("Android document picker unavailable.");}}
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);int slot=request-100;if(slot<0||slot>=12||slot!=pending||result!=RESULT_OK||data==null||data.getData()==null)return;
        Uri uri=data.getData();pending=-1;busy=true;refresh();status.setText("Verifying "+LABEL[slot]+"…");
        back.post(()->{
            File out=new File(session,"verified-"+slot+".copy");String err=null;
            try {
                if (!"content".equals(uri.getScheme())) throw new IOException("Use Android's document picker");
                ImportFiles.install(session,out,VisualSession.expectedSize(slot/2,slot%2!=0),()->getContentResolver().openInputStream(uri),
                    file->VisualSession.verifyInput(slot/2,slot%2!=0,file.getPath())?0:-1);
            } catch(Exception ex){err=ex.getMessage();out=null;}
            File good=out;String msg=err;main.post(()->{if(isDestroyed()){return;}busy=false;if(good!=null){paths[slot]=good;pick[slot].setText(LABEL[slot]+" ✓");status.setText("Verified exact "+LABEL[slot]);}else status.setText("Refused: "+msg);refresh();});
        });
    }
    private void launch(){
        if(busy||running)return;for(File f:paths)if(f==null)return;
        busy=true;refresh();status.setText("Prewarming six exact native regions…");
        back.post(()->{
            try {String[] roms=new String[6],saves=new String[6];
                for(int i=0;i<6;i++){roms[i]=paths[i*2].getPath();saves[i]=paths[i*2+1].getPath();}
                handle=new VisualSession(roms,saves);running=true;
                main.post(()->{if(isDestroyed())return;busy=false;scroll.setVisibility(View.GONE);game.setVisibility(View.VISIBLE);});back.post(tick);
            } catch(Exception ex){main.post(()->{if(isDestroyed())return;busy=false;status.setText("Refused: "+ex.getMessage());refresh();});}
        });
    }
    private final Runnable tick=new Runnable(){public void run(){
        if(!running||handle==null)return;if(!foreground){back.postDelayed(this,80);return;}
        long startTime=SystemClock.uptimeMillis();
        try{int w=handle.step(keys.get(),pixels);if(w<0)throw new IllegalStateException("Native route failed");
            if(handle.pcHandoff().blocked())throw new IllegalStateException("Shared PC requires a compatible canonical owner. No PC changes committed.");
            // Post a bounded independent frame; drop old frames rather than filling UI queue.
            if(!framePending.getAndSet(true)){int[] frame=pixels.clone();main.post(()->{if(!isDestroyed()){bitmap.setPixels(frame,0,240,0,0,240,160);screen.invalidate();world.setText(region(w));}framePending.set(false);});}
            back.postDelayed(this,Math.max(0,17-(SystemClock.uptimeMillis()-startTime)));
        }catch(Exception ex){running=false;handle.close();handle=null;main.post(()->{if(isDestroyed())return;game.setVisibility(View.GONE);scroll.setVisibility(View.VISIBLE);status.setText("Stopped safely: "+ex.getMessage());refresh();});}
    }};
    private static String region(int route){for(int i=0;i<6;i++)if(VisualSession.ROUTE_ORDER[i]==route)return REGIONS[i];return "Unknown world";}
    private final java.util.concurrent.atomic.AtomicBoolean framePending=new java.util.concurrent.atomic.AtomicBoolean();
    private void end(){running=false;keys.set(0);busy=true;back.post(()->{if(handle!=null){handle.close();handle=null;}main.post(()->{if(isDestroyed())return;busy=false;game.setVisibility(View.GONE);scroll.setVisibility(View.VISIBLE);status.setText("Session ended. Original inputs unchanged; next start uses fresh private copies.");refresh();});});}
    @Override protected void onResume(){super.onResume();foreground=true;}
    @Override protected void onPause(){foreground=false;keys.set(0);super.onPause();}
    @Override protected void onDestroy(){running=false;keys.set(0);back.post(()->{if(handle!=null){handle.close();handle=null;}File[] all=session.listFiles();if(all!=null)for(File f:all)f.delete();session.delete();worker.quitSafely();});super.onDestroy();}
}
