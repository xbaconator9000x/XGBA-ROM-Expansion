package org.xgba.persistence;

import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;

/** Private, append-only campaign checkpoints. Exact ROM pins are not the campaign identity.
 *  Integrity hashes detect corruption, not authorship. Call only from a quiesced resident host.
 *  This class does not parse game save formats or assert a caller-supplied migration is safe. */
public final class CampaignStore {
    private static final int MAGIC=0x58474353, VERSION=1, FLASH=131072, MAX_LEDGER=8*1024*1024;
    private static final int MAX_FILE=MAX_LEDGER+7*FLASH+16384;
    private static final String GEN="generation-%020d.xgcs";
    private final Path root;

    public record Region(String world,String saveLayout,String romSha256,String sidecarSha256) {
        public Region { token(world);token(saveLayout);digest(romSha256);digest(sidecarSha256); }
    }
    public record Profile(String ledgerSchema,List<Region> regions) {
        public Profile {
            token(ledgerSchema);regions=List.copyOf(regions);
            if(regions.isEmpty()||regions.size()>7)throw new IllegalArgumentException("1..7 regions required");
            String prev="";
            for(Region r:regions){if(r.world().compareTo(prev)<=0)throw new IllegalArgumentException("Region IDs must be sorted and unique");prev=r.world();}
        }
    }
    /** A reviewed migration is an exact old/new profile pair chosen by the runtime, not by input metadata. */
    public record Compatibility(Profile from,Profile to) {
        public Compatibility {
            Objects.requireNonNull(from);Objects.requireNonNull(to);
            if(!from.ledgerSchema().equals(to.ledgerSchema())||from.regions().size()!=to.regions().size()||from.equals(to))
                throw new IllegalArgumentException("Migration requires same world set/ledger schema, changed pin");
            for(int i=0;i<from.regions().size();i++){
                Region a=from.regions().get(i),b=to.regions().get(i);
                if(!a.world().equals(b.world())||!a.saveLayout().equals(b.saveLayout()))
                    throw new IllegalArgumentException("Migration changes native save layout");
            }
        }
    }
    public static final class Snapshot {
        private final UUID id; private final long generation; private final Profile profile;
        private final Map<String,byte[]> flash;private final byte[] ledger;
        private Snapshot(UUID id,long generation,Profile p,Map<String,byte[]> input,byte[] ledger){
            this.id=Objects.requireNonNull(id);this.generation=generation;this.profile=Objects.requireNonNull(p);
            if(generation<1||input.size()!=p.regions().size()||ledger.length>MAX_LEDGER)throw new IllegalArgumentException("Invalid snapshot contents");
            Map<String,byte[]> copy=new LinkedHashMap<>();
            for(Region r:p.regions()){
                byte[] bytes=input.get(r.world());if(bytes==null||bytes.length!=FLASH)throw new IllegalArgumentException("Invalid regional Flash length");
                copy.put(r.world(),bytes.clone());
            }
            this.flash=Collections.unmodifiableMap(copy);this.ledger=ledger.clone();
        }
        public UUID id(){return id;}public long generation(){return generation;}public Profile profile(){return profile;}
        public Map<String,byte[]> flash(){Map<String,byte[]> result=new LinkedHashMap<>();flash.forEach((k,v)->result.put(k,v.clone()));return result;}
        public byte[] ledger(){return ledger.clone();}
    }
    public CampaignStore(Path privateRoot) throws IOException {
        Files.createDirectories(privateRoot);root=privateRoot.toAbsolutePath().normalize();requireDir(root);
    }
    private static void token(String s){if(s==null||!s.matches("[A-Za-z0-9][A-Za-z0-9._-]{0,127}"))throw new IllegalArgumentException("Invalid ID");}
    private static void digest(String s){if(s==null||!s.matches("[0-9a-f]{64}"))throw new IllegalArgumentException("Invalid SHA-256 pin");}
    private static void requireDir(Path p)throws IOException{if(!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Campaign directory is not a regular directory");}
    private static byte[] hash(byte[] b){try{return MessageDigest.getInstance("SHA-256").digest(b);}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}}
    private Path dir(UUID id){return root.resolve(id.toString());}
    private static Path generationPath(Path d,long g){return d.resolve(String.format(Locale.ROOT,GEN,g));}
    private static byte[] bounded(InputStream in,int cap)throws IOException{
        ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[32768];int total=0;
        for(int n;(n=in.read(buf))!=-1;){if(n==0)continue;if(n>cap-total)throw new IOException("Checkpoint exceeds size bound");total+=n;b.write(buf,0,n);}
        return b.toByteArray();
    }
    private static void blob(DataOutputStream out,byte[] data)throws IOException{out.writeInt(data.length);out.write(hash(data));out.write(data);}
    private static byte[] blob(DataInputStream in,int cap,boolean exact)throws IOException{
        int n=in.readInt();if(n<0||n>cap||(exact&&n!=cap))throw new IOException("Invalid checkpoint blob length");
        byte[] h=new byte[32];in.readFully(h);byte[] b=new byte[n];in.readFully(b);
        if(!MessageDigest.isEqual(h,hash(b)))throw new IOException("Checkpoint blob hash mismatch");return b;
    }
    private static byte[] encode(Snapshot s)throws IOException{
        ByteArrayOutputStream body=new ByteArrayOutputStream();try(DataOutputStream out=new DataOutputStream(body)){
            out.writeInt(MAGIC);out.writeInt(VERSION);out.writeLong(s.id.getMostSignificantBits());out.writeLong(s.id.getLeastSignificantBits());out.writeLong(s.generation);
            out.writeUTF(s.profile.ledgerSchema());out.writeInt(s.profile.regions().size());
            for(Region r:s.profile.regions()){out.writeUTF(r.world());out.writeUTF(r.saveLayout());out.writeUTF(r.romSha256());out.writeUTF(r.sidecarSha256());blob(out,s.flash.get(r.world()));}
            blob(out,s.ledger);
        }
        byte[] b=body.toByteArray();body.write(hash(b));return body.toByteArray();
    }
    private static Snapshot decode(InputStream input)throws IOException{
        byte[] all=bounded(input,MAX_FILE);if(all.length<32)throw new IOException("Truncated checkpoint");
        byte[] b=Arrays.copyOf(all,all.length-32),h=Arrays.copyOfRange(all,all.length-32,all.length);
        if(!MessageDigest.isEqual(hash(b),h))throw new IOException("Checkpoint integrity hash mismatch");
        try(DataInputStream in=new DataInputStream(new ByteArrayInputStream(b))){
            if(in.readInt()!=MAGIC||in.readInt()!=VERSION)throw new IOException("Unsupported checkpoint format/version");
            UUID id=new UUID(in.readLong(),in.readLong());long generation=in.readLong();String schema=in.readUTF();int count=in.readInt();
            if(count<1||count>7)throw new IOException("Bad region count");
            List<Region> regions=new ArrayList<>();Map<String,byte[]> flash=new LinkedHashMap<>();
            for(int i=0;i<count;i++){
                Region r=new Region(in.readUTF(),in.readUTF(),in.readUTF(),in.readUTF());regions.add(r);
                if(flash.put(r.world(),blob(in,FLASH,true))!=null)throw new IOException("Duplicate region");
            }
            byte[] ledger=blob(in,MAX_LEDGER,false);if(in.read()!=-1)throw new IOException("Unexpected trailing bytes");
            return new Snapshot(id,generation,new Profile(schema,regions),flash,ledger);
        }catch(IllegalArgumentException ex){throw new IOException("Invalid checkpoint metadata",ex);}
    }
    private Snapshot latest(Path d,UUID id)throws IOException{
        requireDir(d);long newest=0;
        try(DirectoryStream<Path> stream=Files.newDirectoryStream(d,"generation-*.xgcs")){
            for(Path p:stream){String n=p.getFileName().toString();if(!n.matches("generation-[0-9]{20}[.]xgcs"))throw new IOException("Malformed generation filename");
                try{newest=Math.max(newest,Long.parseLong(n.substring(11,31)));}catch(NumberFormatException e){throw new IOException("Bad generation number",e);}}
        }
        if(newest<1)throw new IOException("No campaign checkpoint");Path p=generationPath(d,newest);
        if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Newest checkpoint is not a regular file");
        try(InputStream in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){
            Snapshot s=decode(in);if(!s.id.equals(id)||s.generation!=newest)throw new IOException("Checkpoint identity/generation mismatch");return s;
        }
    }
    private static void publish(Path d,Snapshot s)throws IOException{
        Path target=generationPath(d,s.generation);if(Files.exists(target,LinkOption.NOFOLLOW_LINKS))throw new IOException("Generation already exists");
        Path tmp=Files.createTempFile(d,"staging-",".tmp");try{
            try(FileOutputStream out=new FileOutputStream(tmp.toFile())){out.write(encode(s));out.getFD().sync();}
            // No non-atomic fallback: a failed publication leaves prior generation untouched.
            Files.move(tmp,target,StandardCopyOption.ATOMIC_MOVE);
        }finally{Files.deleteIfExists(tmp);}
    }
    private interface Operation {Snapshot run(Path d)throws IOException;}
    private static synchronized Snapshot locked(Path d,Operation op)throws IOException{
        requireDir(d);Path lock=d.resolve(".lock");
        try(FileChannel channel=FileChannel.open(lock,StandardOpenOption.CREATE,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            FileLock ignored=channel.lock()){return op.run(d);}
    }
    private static long next(long g)throws IOException{if(g==Long.MAX_VALUE)throw new IOException("Generation exhausted");return g+1;}
    private Snapshot require(UUID id,Path d,long expected,Profile exact)throws IOException{
        Snapshot old=latest(d,id);if(old.generation!=expected||!old.profile.equals(exact))throw new IOException("Stale or incompatible campaign revision");return old;
    }
    /** New random ID is unrelated to any ROM digest, even for identical profiles. */
    public Snapshot create(Profile p,Map<String,byte[]> flash,byte[] ledger)throws IOException{
        UUID id=UUID.randomUUID();Path d=dir(id);Snapshot s=new Snapshot(id,1,p,flash,ledger);Files.createDirectory(d);publish(d,s);return s;
    }
    public Snapshot open(UUID id,Profile exact)throws IOException{
        Snapshot s=latest(dir(id),id);if(!s.profile.equals(exact))throw new IOException("Exact ROM/sidecar profile mismatch; use a reviewed migration");return s;
    }
    /** Commit regional Flash and ledger as one version, never partially. */
    public Snapshot commit(UUID id,long expected,Profile exact,Map<String,byte[]> flash,byte[] ledger)throws IOException{
        return locked(dir(id),d->{require(id,d,expected,exact);Snapshot s=new Snapshot(id,next(expected),exact,flash,ledger);publish(d,s);return s;});
    }
    public Snapshot migrate(UUID id,long expected,Compatibility reviewed)throws IOException{
        return locked(dir(id),d->{Snapshot old=require(id,d,expected,reviewed.from());
            Snapshot s=new Snapshot(id,next(expected),reviewed.to(),old.flash,old.ledger);publish(d,s);return s;});
    }
    /** Caller writes to an owner-selected backup stream. No ROM or sidecar payload is included. */
    public void exportBackup(UUID id,Profile exact,OutputStream out)throws IOException{out.write(encode(open(id,exact)));out.flush();}
    /** Restore is a new generation, never an overwrite/rollback of a prior file. */
    public Snapshot restore(UUID id,long expected,Profile exact,InputStream backup)throws IOException{
        Snapshot saved=decode(backup);if(!saved.id.equals(id)||!saved.profile.equals(exact))throw new IOException("Backup belongs to a different campaign/profile");
        return locked(dir(id),d->{require(id,d,expected,exact);Snapshot s=new Snapshot(id,next(expected),exact,saved.flash,saved.ledger);publish(d,s);return s;});
    }
    /** New install: import a verified backup only if its stable ID is not already present. */
    public Snapshot importBackup(Profile exact,InputStream backup)throws IOException{
        Snapshot saved=decode(backup);if(!saved.profile.equals(exact))throw new IOException("Backup exact profile mismatch");
        Path d=dir(saved.id);Files.createDirectory(d);publish(d,saved);return saved;
    }
}
