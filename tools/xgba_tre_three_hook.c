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
enum { ARM_V2=0x58475232u, REQUEST_V2=0x58524732u };
struct Request {
    u32 armed, request, target, active;
    u16 display, backdrop;
    u8 name[18], type;
    u32 ready_mask;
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

static const u8 johto[] = {0xc2,0x2d,0xcd,0x00,0xc4,0xe3,0xdc,0xe8,0xe3,0xff};

static void set_page(volatile u8 *data, unsigned page)
{
    if (page==0)
    {
        for(unsigned i=0;i<18u;i++) data[12u+i]=MAIL.name[i];
        data[10]=MAIL.type;
        DRAW_FOOTER();
        switch_display(MAIL.display,MAIL.backdrop);
    }
    else
    {
        const u8 *label=(page==1u)?hoenn:johto;
        for (unsigned i=0; i<18u; i++)
        {
            data[12u+i]=label[i];
            if(label[i]==0xff) break;
        }
        data[10]=2u;
        DRAW_FOOTER();
        switch_display(MAIL.display&~0x1400u,page==1u?0x3524u:0x5ec1u);
    }
    MAIL.active=page;
}

__attribute__((section(".text.entry"))) void xgba_rocket_return(void)
{
    volatile u8 *const data=FLY_DATA;
    u16 keys=NEW_KEYS;
    if (MAIL.request==REQUEST_V2) return;
    if (keys&0x300u)
    {
        unsigned active=MAIL.active;
        if(!active)
        {
            MAIL.display=DISPLAY;
            MAIL.backdrop=BACKDROP;
            MAIL.type=data[10];
            for (unsigned i=0;i<18u;i++)MAIL.name[i]=data[12u+i];
        }
        unsigned next=active+((keys&0x100u)?1u:2u);
        set_page(data,next>=3u?next-3u:next);
        return;
    }
    if (!MAIL.active)
    {
        STOCK_FLY();
        return;
    }
    if (keys&2u)
    {
        set_page(data,0u);
        return;
    }
    if (keys&1u)
    {
        if(MAIL.armed==ARM_V2 && (MAIL.ready_mask&(1u<<MAIL.active)))
        {
            MAIL.target=MAIL.active;
            MAIL.request=REQUEST_V2;
        }
        else
        {
            for (unsigned i=0;i<sizeof(unavailable);i++)data[12u+i]=unavailable[i];
            DRAW_FOOTER();
        }
    }
}
