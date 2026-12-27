package org.xgba.preflight;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

public final class ImportFiles {
    public interface Source { InputStream open() throws IOException; }
    public interface Verifier { int check(File file); }
    public static final class Rejected extends IOException {
        Rejected(String message) { super(message); }
    }

    public static void clearInterrupted(File directory) throws IOException {
        File[] staged = directory.listFiles((dir, name) ->
            name.startsWith("incoming-") && name.endsWith(".tmp"));
        if (staged != null) for (File file : staged) Files.deleteIfExists(file.toPath());
    }

    public static void install(File directory, File target, int length, Source source, Verifier verifier)
        throws IOException {
        if (length <= 0 || length > (32 << 20)) throw new Rejected("Unsupported input slot.");
        Files.createDirectories(directory.toPath());
        File staged = File.createTempFile("incoming-", ".tmp", directory);
        try {
            try (InputStream input = source.open(); OutputStream output = Files.newOutputStream(staged.toPath())) {
                if (input == null) throw new IOException("No input stream");
                byte[] buffer = new byte[32768];
                int remaining = length;
                while (remaining > 0) {
                    int size = input.read(buffer, 0, Math.min(buffer.length, remaining));
                    if (size <= 0) throw new Rejected("Wrong file size for this slot.");
                    output.write(buffer, 0, size);
                    remaining -= size;
                }
                if (input.read() != -1) throw new Rejected("Wrong file size for this slot.");
            }
            if (verifier.check(staged) != 0)
                throw new Rejected("The file isn't the exact prepared input expected for this slot.");
            Files.move(staged.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE,
                StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(staged.toPath());
        }
    }
}
