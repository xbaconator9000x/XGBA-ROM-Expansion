package org.xgba.preflight;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.nio.file.Files;
import java.util.Arrays;

public final class ImportFilesTest {
    private interface Step { void run() throws Exception; }
    private static void rejected(Step attempt) throws Exception {
        try { attempt.run(); }
        catch (ImportFiles.Rejected expected) { return; }
        throw new AssertionError("accepted invalid input");
    }

    public static void main(String[] args) throws Exception {
        File dir = Files.createTempDirectory("xgba-import-test").toFile();
        File slot = new File(dir, "slot-1.gba");
        byte[] good = {1, 2, 3};
        try {
            ImportFiles.install(dir, slot, good.length, () -> new ByteArrayInputStream(good),
                file -> file.length() == good.length ? 0 : -1);
            rejected(() -> ImportFiles.install(dir, slot, 3, () -> new ByteArrayInputStream(new byte[]{1, 2}),
                file -> { throw new AssertionError("called verifier on short input"); }));
            rejected(() -> ImportFiles.install(dir, slot, 3, () -> new ByteArrayInputStream(new byte[]{1, 2, 3, 4}),
                file -> { throw new AssertionError("called verifier on oversized input"); }));
            rejected(() -> ImportFiles.install(dir, slot, 3, () -> new ByteArrayInputStream(new byte[]{4, 5, 6}),
                file -> -3));
            if (!Arrays.equals(good, Files.readAllBytes(slot.toPath()))) throw new AssertionError("verified copy overwritten");
            File orphan = File.createTempFile("incoming-", ".tmp", dir);
            Files.write(orphan.toPath(), good);
            ImportFiles.clearInterrupted(dir);
            if (orphan.exists()) throw new AssertionError("interrupted stage not removed");
            File[] files = dir.listFiles();
            if (files == null || files.length != 1) throw new AssertionError("leaked staged copy");
            System.out.println("PASS: valid import, short/oversized/wrong identity rejection, atomic preservation, cleanup");
        } finally {
            Files.deleteIfExists(slot.toPath());
            Files.deleteIfExists(dir.toPath());
        }
    }
}
