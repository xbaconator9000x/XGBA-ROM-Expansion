package org.xgba.preflight;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.File;
import java.io.IOException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.xgba.tardisprivate.BundleCheck;

public final class MainActivity extends Activity {
    private static final String[] WORLDS = {"FireRed", "Emerald Expansion", "Ghost Grey",
        "Unbound", "Odyssey", "Radical Red", "Heart & Soul"};
    private static final int PICK_BASE = 100;
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private final Button[] buttons = new Button[14];
    private final boolean[] matched = new boolean[14];
    private TextView status;
    private Button check;
    private Button clear;
    private File directory;
    private int pending = -1;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        directory = new File(getNoBackupFilesDir(), "resident-preflight");
        if (saved != null) pending = saved.getInt("pending", -1);
        ScrollView scroll = new ScrollView(this);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        int pad = Math.round(16 * getResources().getDisplayMetrics().density);
        content.setPadding(pad, pad, pad, pad);
        scroll.addView(content);
        setContentView(scroll);
        TextView description = new TextView(this);
        description.setText("XGBA owner-file preflight only\n\nChoose your own exact prepared ROM and matching Flash save for each world. Stock ROMs and arbitrary saves will not pass this proof. Files are copied into private app storage. No games start here.");
        content.addView(description);
        status = new TextView(this);
        content.addView(status);
        for (int i = 0; i < WORLDS.length; i++) {
            TextView world = new TextView(this);
            world.setText(WORLDS[i]);
            content.addView(world);
            for (int j = 0; j < 2; j++) {
                int index = i * 2 + j;
                Button button = new Button(this);
                buttons[index] = button;
                label(index);
                button.setOnClickListener(v -> pick(index));
                content.addView(button);
            }
        }
        check = new Button(this);
        check.setText("Verify all seven pairs");
        check.setOnClickListener(v -> work("Checking private copies…",
            () -> "Reviewed all current private copies."));
        content.addView(check);
        clear = new Button(this);
        clear.setText("Remove all imported copies");
        clear.setOnClickListener(v -> new android.app.AlertDialog.Builder(this)
            .setMessage("Remove the private preflight copies? Your originals will not change.")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Remove", (dialog, which) -> clearCopies()).show());
        content.addView(clear);
        work("Checking private copies…", () -> {
            ImportFiles.clearInterrupted(directory);
            return "";
        });
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        out.putInt("pending", pending);
        super.onSaveInstanceState(out);
    }

    private void label(int index) {
        buttons[index].setText((matched[index] ? "Replace verified " : "Choose ")
            + (index % 2 == 1 ? "Flash save" : "ROM"));
    }

    private File path(int index) {
        return new File(directory, "slot-" + (index / 2 + 1) + (index % 2 == 1 ? ".sav" : ".gba"));
    }

    private void pick(int index) {
        Intent request = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        request.addCategory(Intent.CATEGORY_OPENABLE);
        request.setType("*/*");
        request.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        pending = index;
        try { startActivityForResult(request, PICK_BASE + index); }
        catch (android.content.ActivityNotFoundException e) {
            pending = -1;
            status.setText("Android's file picker is unavailable.");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        int index = request - PICK_BASE;
        if (index < 0 || index >= buttons.length || index != pending) return;
        pending = -1;
        if (result != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        if (!"content".equals(uri.getScheme())) {
            status.setText("Choose a file through Android's document picker.");
            return;
        }
        work("Checking selected file…", () -> {
            int slot = index / 2 + 1;
            boolean save = index % 2 == 1;
            ImportFiles.install(directory, path(index), BundleCheck.expectedSize(slot, save),
                () -> getContentResolver().openInputStream(uri),
                file -> BundleCheck.verifyInput(slot, save, file.getPath()));
            return "Verified " + WORLDS[slot - 1] + (save ? " Flash save." : " ROM.");
        });
    }

    private void clearCopies() {
        work("Removing private copies…", () -> {
            for (int i = 0; i < matched.length; i++)
                java.nio.file.Files.deleteIfExists(path(i).toPath());
            return "Private copies removed.";
        });
    }

    private interface Operation { String run() throws IOException; }

    private void work(String working, Operation operation) {
        status.setText(working);
        controls(false);
        IO.execute(() -> {
            String message;
            boolean[] current = new boolean[14];
            try {
                try { message = operation.run(); }
                catch (ImportFiles.Rejected e) { message = e.getMessage(); }
                catch (IOException | SecurityException e) {
                    message = "Couldn't access the selected file or private storage. No original was modified.";
                }
                for (int i = 0; i < current.length; i++)
                    current[i] = path(i).isFile() && BundleCheck.verifyInput(i / 2 + 1,
                        i % 2 == 1, path(i).getPath()) == BundleCheck.OK;
            } catch (LinkageError e) {
                message = "The native ARM64 verifier could not be loaded.";
            }
            String note = message;
            runOnUiThread(() -> {
                if (isDestroyed() || isFinishing()) return;
                int pairs = 0;
                for (int i = 0; i < current.length; i++) {
                    matched[i] = current[i];
                    label(i);
                    if (i % 2 == 1 && current[i] && current[i - 1]) pairs++;
                }
                status.setText((note.isEmpty() ? "" : note + "\n") + pairs + "/7 pairs verified. "
                    + (pairs == 7 ? "All exact inputs matched. Gameplay is not available in this app." : ""));
                controls(true);
            });
        });
    }

    private void controls(boolean enabled) {
        for (Button button : buttons) button.setEnabled(enabled);
        clear.setEnabled(enabled);
        check.setEnabled(enabled);
    }
}
