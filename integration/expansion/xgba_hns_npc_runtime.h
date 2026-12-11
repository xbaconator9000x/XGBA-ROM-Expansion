#ifndef XGBA_HNS_NPC_RUNTIME_H
#define XGBA_HNS_NPC_RUNTIME_H

/* Exact original loadword/callstd/end. Only the text pointer is rewritten
 * to point at the owned, persistent bytes of this authenticated page. */
#define XGBA_HNS_EVENT_PAGE 256u
#define XGBA_HNS_HEADER 32u
#define XGBA_HNS_SCRIPT 9u

static unsigned XgbaHnsLe16(const unsigned char *data)
{
    return data[0] | ((unsigned)data[1] << 8);
}

static unsigned XgbaHnsLe32(const unsigned char *data)
{
    return XgbaHnsLe16(data) | (XgbaHnsLe16(data + 2) << 16);
}

static int XgbaHnsRelocateNpc(unsigned char *page, unsigned length, unsigned textAddress)
{
    unsigned i, textSize;
    unsigned char *script;
    if (!page || length != XGBA_HNS_EVENT_PAGE ||
            page[0]!='X' || page[1]!='4' || page[2]!='8' || page[3]!='N' ||
            page[4]!=1u || page[5]!=2u || page[6]!=0u || page[7]!=4u || page[8]!=7u ||
            XgbaHnsLe16(page+9)!=39u || XgbaHnsLe16(page+11)!=22u ||
            XgbaHnsLe16(page+13)!=406u || XgbaHnsLe32(page+15)!=0x390519u ||
            XgbaHnsLe32(page+19)!=0x3908e6u || XgbaHnsLe16(page+23)!=XGBA_HNS_SCRIPT)
        return 0;
    textSize = XgbaHnsLe16(page+25);
    if (!textSize || textSize > length-XGBA_HNS_HEADER-XGBA_HNS_SCRIPT ||
            textAddress < 0x02000000u || textAddress > 0x02040000u-textSize)
        return 0;
    script=page+XGBA_HNS_HEADER;
    if (script[0]!=0x0fu || script[1]!=0u || XgbaHnsLe32(script+2)!=0x083908e6u ||
            script[6]!=9u || script[7]!=2u || script[8]!=2u)
        return 0;
    for (i=0; i<textSize; i++)
        if ((script[XGBA_HNS_SCRIPT+i]==0xffu)!=(i==textSize-1u))
            return 0;
    for (i=0; i<4u; i++)
        script[2u+i]=(unsigned char)(textAddress>>(8u*i));
    return 1;
}
#endif
