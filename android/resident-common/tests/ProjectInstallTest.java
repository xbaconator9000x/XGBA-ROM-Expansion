package org.xgba.tester;
import java.io.*;import java.nio.file.*;import java.security.*;import java.util.*;
public final class ProjectInstallTest {
 static final byte[] ROM=new byte[256], SAVE=new byte[131072];static final String DIGEST;
 static{try{new Random(1).nextBytes(ROM);new Random(2).nextBytes(SAVE);DIGEST=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(ROM));}catch(Exception e){throw new AssertionError(e);}}
 static Path stage(Path root,String id,boolean changed)throws Exception{Path d=Files.createDirectory(root.resolve("incoming-"+id));Files.write(d.resolve("game.gba"),ROM);Files.write(d.resolve("sidecar.bin"),changed?new byte[]{2}:new byte[]{1});Files.write(d.resolve("manifest.json"),new byte[]{3});return d;}
 static void check(boolean b){if(!b)throw new AssertionError();}
 static void refuses(Path root,Path incoming)throws Exception{try{ProjectInstall.activate(root.toFile(),incoming.toFile(),DIGEST);throw new AssertionError("Unexpected acceptance");}catch(IOException expected){}}
 public static void main(String[] args)throws Exception{
  Path root=Files.createTempDirectory("legacy-project-test");Path legacy=root.resolve(DIGEST.substring(0,24));Files.move(stage(root,"first",false),legacy);Files.write(legacy.resolve("private-save.sav"),SAVE);
  check(ProjectInstall.activate(root.toFile(),stage(root,"reimport",false).toFile(),DIGEST).toPath().equals(legacy));check(Arrays.equals(Files.readAllBytes(legacy.resolve("private-save.sav")),SAVE));
  refuses(root,stage(root,"changed",true));check(Arrays.equals(Files.readAllBytes(legacy.resolve("sidecar.bin")),new byte[]{1}));check(Arrays.equals(Files.readAllBytes(legacy.resolve("private-save.sav")),SAVE));
  Path other=Files.createTempDirectory("new-project-test");Path full=ProjectInstall.activate(other.toFile(),stage(other,"new",false).toFile(),DIGEST).toPath();check(full.getFileName().toString().equals(DIGEST));Files.write(full.resolve("private-save.sav"),SAVE);check(ProjectInstall.activate(other.toFile(),stage(other,"reimport",false).toFile(),DIGEST).toPath().equals(full));check(Arrays.equals(Files.readAllBytes(full.resolve("private-save.sav")),SAVE));
  Files.write(full.resolve("game.gba"),new byte[]{9});refuses(other,stage(other,"collision",false));check(Arrays.equals(Files.readAllBytes(full.resolve("private-save.sav")),SAVE));
  System.out.println("PASS_LEGACY_SAVE_PATH_EXACT_REIMPORT_IMMUTABLE_BUNDLE_NEW_FULL_DIGEST_REFUSE_CHANGED");
 }
}
