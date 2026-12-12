/* Tiny opt-in ARM7TDMI companion, only for the hash-pinned TRE 3.06 donor.
 * This callback is entered only by the original Party -> Fly input handler
 * after the native requirements pass. No original town or warp is replaced. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef void (*VoidFn)(void);
#define STOCK_FLY ((VoidFn)0x08192e79u)
#define DRAW_FOOTER ((VoidFn)0x08192b81u)
#define DISPLAY (*(volatile u16 *)0x04000000u)
#define VCOUNT (*(volatile u16 *)0x04000006u)
#define BACKDROP (*(volatile u16 *)0x05000000u)
#define NEW_KEYS (*(volatile u16 *)0x03005cfau)
#define FLY_DATA (*(volatile u8 **)0x0203a304u)
enum { ARM_V1=0x58475231u, REQUEST_V1=0x58524731u };
struct Request {
    u32 armed, request, target, active;
    u16 display, backdrop;
    u8 name[18], type;
};
#define MAIL (*(volatile struct Request *)0x0203ffc0u)
static const u8 hoenn[] = {0xbf,0xe1,0xd9,0xe6,0xd5,0xe0,0xd8,0x00,0xc2,0xe3,0xe1,0xd9,0xff};
static const u8 unavailable[] = {0xcf,0xe2,0xd5,0xea,0xd5,0xdd,0xe0,0xd5,0xd6,0xe0,0xd9,0xff};

static void switch_display(u16 display,u16 backdrop)
{
    /* Avoid writing the display bits in the active scanlines. */
    while (VCOUNT<160u || VCOUNT>218u) {}
    BACKDROP=backdrop;
    DISPLAY=display;
}

__attribute__((section(".text.entry"))) void xgba_rocket_return(void)
{
    volatile u8 *const data=FLY_DATA;
    u16 keys=NEW_KEYS;
    if (MAIL.request==REQUEST_V1) return;
    if (keys&0x300u)
    {
        if (MAIL.active)
        {
            for (unsigned i=0;i<18u;i++)data[12u+i]=MAIL.name[i];
            data[10]=MAIL.type;
            DRAW_FOOTER();
            switch_display(MAIL.display,MAIL.backdrop);
            MAIL.active=0;
        }
        else
        {
            MAIL.display=DISPLAY;
            MAIL.backdrop=BACKDROP;
            MAIL.type=data[10];
            for (unsigned i=0;i<18u;i++)MAIL.name[i]=data[12u+i];
            for (unsigned i=0;i<sizeof(hoenn);i++)data[12u+i]=hoenn[i];
            data[10]=2u;
            DRAW_FOOTER();
            switch_display(MAIL.display&~0x1400u,0x3524u);
            MAIL.active=1;
        }
        return;
    }
    if (!MAIL.active)
    {
        STOCK_FLY();
        return;
    }
    if (keys&2u)
    {
        for (unsigned i=0;i<18u;i++)data[12u+i]=MAIL.name[i];
        data[10]=MAIL.type;
        DRAW_FOOTER();
        switch_display(MAIL.display,MAIL.backdrop);
        MAIL.active=0;
        return;
    }
    if (keys&1u)
    {
        if(MAIL.armed==ARM_V1)
        {
            MAIL.target=1u;
            MAIL.request=REQUEST_V1;
        }
        else
        {
            /* Footer name buffer bound is 18, reserve one EOS. */
            for (unsigned i=0;i<sizeof(unavailable);i++)data[12u+i]=unavailable[i];
            data[29]=0xff;
            DRAW_FOOTER();
        }
    }
}
