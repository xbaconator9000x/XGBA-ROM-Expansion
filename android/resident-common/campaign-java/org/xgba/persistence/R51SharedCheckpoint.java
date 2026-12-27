package org.xgba.persistence;

import java.io.IOException;
import java.util.*;

/** Exact R51 one-Cyndaquil/Potion checkpoint adapter. It does NOT mount a ROM or
 *  accept arbitrary live saves. The caller must provide the earlier reviewed native
 *  receipt; the native code computes and authenticates each projected Flash byte.
 *  Neither this adapter nor CampaignStore is used by the visual-only Android pilot. */
public final class R51SharedCheckpoint {
    public static final int FLASH=131072, LEDGER=208;
    private static final String NO_EXTERNAL_PACK="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
    public static final CampaignStore.Profile PROFILE=new CampaignStore.Profile("r51-cyndaquil-potion-v1",List.of(
        new CampaignStore.Region("firered","fr-v10", "9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3",NO_EXTERNAL_PACK),
        new CampaignStore.Region("heart-soul","hs-v206", "4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0",NO_EXTERNAL_PACK)));
    static {System.loadLibrary("xgba_r51_shared");}
    static native byte[] nativeStage(int step,byte[] hns,byte[] fr,byte[] nativeAfter,byte[] priorLedger)throws IOException;
    private final CampaignStore store;
    public R51SharedCheckpoint(CampaignStore store){this.store=Objects.requireNonNull(store);}
    private record Candidate(Map<String,byte[]> flash,byte[] ledger){}
    private static Candidate stage(int step,byte[] h,byte[] f,byte[] a,byte[] l)throws IOException{
        byte[] result=nativeStage(step,h,f,a,l);
        if(result==null||result.length!=2*FLASH+LEDGER)throw new IOException("Native stage geometry mismatch");
        byte[] ledger=Arrays.copyOfRange(result,2*FLASH,result.length);
        if(ledger[0]!='X'||ledger[1]!='G'||ledger[2]!='R'||ledger[3]!='1'||ledger[4]!=1||ledger[5]!=(step==1?1:7)||ledger[6]!=(step==2?0:1)||ledger[8]!=(step+1))throw new IOException("Native stage owner/schema mismatch");
        return new Candidate(Map.of("heart-soul",Arrays.copyOfRange(result,0,FLASH),"firered",Arrays.copyOfRange(result,FLASH,2*FLASH)),ledger);
    }
    public CampaignStore.Snapshot create(byte[] reviewedJohto,byte[] reviewedKanto)throws IOException{
        Candidate c=stage(0,reviewedJohto,reviewedKanto,new byte[0],new byte[0]);return store.create(PROFILE,c.flash(),c.ledger());
    }
    private CampaignStore.Snapshot commit(UUID id,long expected,int step,byte[] nativeAfter)throws IOException{
        CampaignStore.Snapshot old=store.open(id,PROFILE);
        if(old.generation()!=expected||expected!=step)throw new IOException("Stale or unsupported R51 generation");
        Map<String,byte[]> flash=old.flash();Candidate c=stage(step,flash.get("heart-soul"),flash.get("firered"),nativeAfter,old.ledger());
        return store.commit(id,expected,PROFILE,c.flash(),c.ledger());
    }
    public CampaignStore.Snapshot outward(UUID id,long expected)throws IOException{return commit(id,expected,1,new byte[0]);}
    public CampaignStore.Snapshot returnAfterReviewedSave(UUID id,long expected,byte[] reviewedFireRedSave)throws IOException{return commit(id,expected,2,reviewedFireRedSave);}
}
