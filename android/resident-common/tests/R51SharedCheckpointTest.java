package org.xgba.persistence;
import java.io.*;import java.nio.file.*;import java.util.*;
public final class R51SharedCheckpointTest {
    static void check(boolean b){if(!b)throw new AssertionError();}
    interface Op {void run()throws Exception;}
    static void refuses(Op op)throws Exception{try{op.run();throw new AssertionError("Unexpected success");}catch(IOException expected){}}
    static byte[] privateRead(Path d,String name)throws IOException{return Files.readAllBytes(d.resolve(name+".private.sav"));}
    static void exact(CampaignStore.Snapshot s,byte[] h,byte[] f,int gen,int owner,int potion){check(s.generation()==gen);check(Arrays.equals(s.flash().get("heart-soul"),h));check(Arrays.equals(s.flash().get("firered"),f));check(s.ledger().length==208&&s.ledger()[5]==owner&&s.ledger()[6]==potion);}
    public static void main(String[] args)throws Exception{
        Path root=Files.createTempDirectory("xgba-r51-native-jni");CampaignStore store=new CampaignStore(root);R51SharedCheckpoint bridge=new R51SharedCheckpoint(store);
        refuses(()->bridge.create(new byte[131072],new byte[131072]));refuses(()->R51SharedCheckpoint.nativeStage(3,new byte[0],new byte[0],new byte[0],new byte[0]));
        if(args.length==0){System.out.println("PASS_R51_JNI_REFUSES_UNREVIEWED_INPUT_NO_PRIVATE_RECEIPTS");return;}
        Path d=Path.of(args[0]);byte[] h=privateRead(d,"hns-departure"),f=privateRead(d,"fr-first"),projected=privateRead(d,"fr-projected"),fSaved=privateRead(d,"fr-departure"),hReturned=privateRead(d,"hns-return");
        byte[] wrong=h.clone();wrong[123]^=1;refuses(()->bridge.create(wrong,f));CampaignStore.Snapshot init=bridge.create(h,f);UUID id=init.id();exact(init,h,f,1,7,1);
        var sent=bridge.outward(id,1);exact(sent,h,projected,2,1,1);refuses(()->bridge.outward(id,1));
        var restart=new CampaignStore(root);var freshBridge=new R51SharedCheckpoint(restart);exact(restart.open(id,R51SharedCheckpoint.PROFILE),h,projected,2,1,1);
        byte[] corrupt=fSaved.clone();corrupt[42]^=1;refuses(()->freshBridge.returnAfterReviewedSave(id,2,corrupt));exact(restart.open(id,R51SharedCheckpoint.PROFILE),h,projected,2,1,1);
        byte[] badLedger=sent.ledger();badLedger[6]=0;refuses(()->R51SharedCheckpoint.nativeStage(2,h,projected,fSaved,badLedger));
        var back=freshBridge.returnAfterReviewedSave(id,2,fSaved);exact(back,hReturned,fSaved,3,7,0);refuses(()->freshBridge.returnAfterReviewedSave(id,2,fSaved));
        var cold=new CampaignStore(root);exact(cold.open(id,R51SharedCheckpoint.PROFILE),hReturned,fSaved,3,7,0);
        check(Arrays.equals(privateRead(d,"hns-departure"),h));check(Arrays.equals(privateRead(d,"fr-first"),f));check(Arrays.equals(privateRead(d,"fr-departure"),fSaved));
        System.out.println("PASS_R51_NATIVE_JNI_ATOMIC_CAMPAIGN_OUTBOUND_HEALED_RETURN_COLD_EXACT_FLASH_AND_LEDGER");
    }
}
