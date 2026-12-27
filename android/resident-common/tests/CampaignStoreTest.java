package org.xgba.persistence;
import java.io.*;
import java.nio.file.*;
import java.util.*;
public final class CampaignStoreTest {
    interface Op {void run()throws Exception;}
    static void refuses(Op op)throws Exception{try{op.run();throw new AssertionError("Unexpected acceptance");}catch(IOException|IllegalArgumentException expected){}}
    static void check(boolean ok){if(!ok)throw new AssertionError();}
    static byte[] flash(int n){byte[] b=new byte[131072];new Random(n).nextBytes(b);return b;}
    static String sha(char n){return String.valueOf(n).repeat(64);}
    static CampaignStore.Profile profile(char pin){return new CampaignStore.Profile("ledger-v1",List.of(
        new CampaignStore.Region("johto","hs-v206",sha(pin),sha('b')),
        new CampaignStore.Region("kanto","fr-v10",sha('c'),sha('d'))));}
    static void equal(CampaignStore.Snapshot s,Map<String,byte[]> flash,byte[] ledger){check(Arrays.equals(s.ledger(),ledger));for(String k:flash.keySet())check(Arrays.equals(flash.get(k),s.flash().get(k)));}
    public static void main(String[] args)throws Exception{
        Path root=Files.createTempDirectory("campaign-store-test");
        CampaignStore store=new CampaignStore(root);var first=profile('a');var second=profile('e');
        var f1=Map.of("johto",flash(1),"kanto",flash(2));byte[] l1={3,4,5};
        var a=store.create(first,f1,l1);UUID id=a.id();check(a.generation()==1);equal(a,f1,l1);
        var same=store.create(first,f1,l1);check(!same.id().equals(id));
        a.flash().get("johto")[0]^=1;a.ledger()[0]^=1;equal(a,f1,l1);
        var f2=Map.of("johto",flash(3),"kanto",flash(4));byte[] l2={7,8,9};
        var b=store.commit(id,1,first,f2,l2);check(b.generation()==2);equal(b,f2,l2);
        CampaignStore cold=new CampaignStore(root);equal(cold.open(id,first),f2,l2);
        refuses(()->cold.open(id,second));refuses(()->cold.commit(id,1,first,f1,l1));
        refuses(()->cold.commit(id,2,first,Map.of("johto",flash(9)),l1));equal(cold.open(id,first),f2,l2);
        var wrong=new CampaignStore.Profile("ledger-v1",List.of(new CampaignStore.Region("johto","incompatible",sha('e'),sha('b')),new CampaignStore.Region("kanto","fr-v10",sha('c'),sha('d'))));
        refuses(()->new CampaignStore.Compatibility(first,wrong));refuses(()->cold.migrate(id,2,new CampaignStore.Compatibility(second,first)));
        var migrated=cold.migrate(id,2,new CampaignStore.Compatibility(first,second));check(migrated.id().equals(id)&&migrated.generation()==3);equal(migrated,f2,l2);
        refuses(()->cold.open(id,first));equal(new CampaignStore(root).open(id,second),f2,l2);
        ByteArrayOutputStream out=new ByteArrayOutputStream();cold.exportBackup(id,second,out);byte[] backup=out.toByteArray();
        var fourth=cold.commit(id,3,second,f1,l1);check(fourth.generation()==4);equal(fourth,f1,l1);
        byte[] corrupt=backup.clone();corrupt[100]^=1;
        refuses(()->cold.restore(id,4,second,new ByteArrayInputStream(corrupt)));refuses(()->cold.restore(id,4,second,new ByteArrayInputStream(Arrays.copyOf(backup,backup.length-1))));
        refuses(()->cold.restore(same.id(),1,first,new ByteArrayInputStream(backup)));equal(cold.open(id,second),f1,l1);
        var restored=cold.restore(id,4,second,new ByteArrayInputStream(backup));check(restored.generation()==5);equal(restored,f2,l2);
        equal(new CampaignStore(root).open(id,second),f2,l2);
        Path other=Files.createTempDirectory("campaign-new-install");CampaignStore imported=new CampaignStore(other);
        refuses(()->imported.importBackup(first,new ByteArrayInputStream(backup)));
        var install=imported.importBackup(second,new ByteArrayInputStream(backup));check(install.id().equals(id)&&install.generation()==3);equal(install,f2,l2);
        refuses(()->imported.importBackup(second,new ByteArrayInputStream(backup)));equal(new CampaignStore(other).open(id,second),f2,l2);
        Path dir=root.resolve(id.toString());try(var stream=Files.list(dir)){check(stream.filter(p->p.getFileName().toString().endsWith(".xgcs")).count()==5);}
        // A partial staging file is ignored; corrupt newest committed file never silently falls back.
        Files.write(dir.resolve("staging-crash.tmp"),new byte[]{1});equal(new CampaignStore(root).open(id,second),f2,l2);
        Path newest=dir.resolve("generation-00000000000000000005.xgcs");byte[] bytes=Files.readAllBytes(newest);bytes[50]^=1;Files.write(newest,bytes);
        refuses(()->new CampaignStore(root).open(id,second));
        System.out.println("PASS_STABLE_UUID_TWO_REGIONS_EXACT_PIN_MIGRATION_ATOMIC_GENERATIONS_BACKUP_RESTORE_FAIL_CLOSED");
    }
}
