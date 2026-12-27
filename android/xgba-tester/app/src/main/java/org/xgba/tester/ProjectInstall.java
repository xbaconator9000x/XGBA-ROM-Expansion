package org.xgba.tester;

import java.io.*;
import java.nio.file.*;
import java.security.*;

/** Keeps previously validated bundles immutable and preserves the legacy private-save.sav path.
 *  A different ROM hash is not by itself proof of compatible native save layout. */
final class ProjectInstall {
    private static final String[] MEMBERS={"game.gba","sidecar.bin","manifest.json"};
    private static void dir(Path p)throws IOException{if(!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Project is not a regular directory");}
    private static byte[] sha(Path p)throws IOException{
        if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Project member missing or irregular");
        try{
            MessageDigest d=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[32768];
            try(InputStream in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){for(int n;(n=in.read(buf))!=-1;)d.update(buf,0,n);}
            return d.digest();
        }catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
    }
    static synchronized File activate(File rootFile,File incomingFile,String exactSha)throws IOException{
        if(exactSha==null||!exactSha.matches("[0-9a-f]{64}"))throw new IOException("Invalid cartridge digest");
        Path root=rootFile.toPath().toAbsolutePath().normalize(),incoming=incomingFile.toPath().toAbsolutePath().normalize();
        dir(root);dir(incoming);if(!root.equals(incoming.getParent())||!incoming.getFileName().toString().startsWith("incoming-"))throw new IOException("Unexpected import workspace");
        StringBuilder actual=new StringBuilder(64);for(byte b:sha(incoming.resolve(MEMBERS[0])))actual.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
        if(!actual.toString().equals(exactSha))throw new IOException("Incoming ROM identity mismatch");
        Path full=root.resolve(exactSha),legacy=root.resolve(exactSha.substring(0,24));
        boolean hasFull=Files.exists(full,LinkOption.NOFOLLOW_LINKS),hasLegacy=Files.exists(legacy,LinkOption.NOFOLLOW_LINKS);
        if(hasFull&&hasLegacy)throw new IOException("Two existing project paths for this cartridge; neither save changed");
        if(hasFull||hasLegacy){
            Path existing=hasFull?full:legacy;dir(existing);
            for(String member:MEMBERS)if(!MessageDigest.isEqual(sha(existing.resolve(member)),sha(incoming.resolve(member))))
                throw new IOException("Bundle differs from the existing verified project; original save retained. A reviewed migration is needed.");
            // Reuse exact existing location rather than copying, deleting or replacing its immutable assets.
            for(String member:MEMBERS)Files.delete(incoming.resolve(member));Files.delete(incoming);return existing.toFile();
        }
        // New exact identity is installed atomically; no partial bundle becomes visible.
        Files.move(incoming,full,StandardCopyOption.ATOMIC_MOVE);return full.toFile();
    }
}
