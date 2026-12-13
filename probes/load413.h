/* SPDX-License-Identifier: MIT. Deterministic synthetic guest loads. */
#if LOAD413 & 2
static volatile DWORD seed413=1;
static void cpuBatch413(unsigned count, DWORD expected) {
    DWORD x=seed413;
    for (unsigned i=0;i<count;i++) {
        x^=x<<13; x^=x>>17; x^=x<<5;
    }
    if (x!=expected) ExitProcess(41);
}
static void cpu413(void) {
#ifndef CPU414_K
#define CPU414_K 1500
#endif
    for(unsigned i=0;i<CPU414_K/300;i++) cpuBatch413(300000,0x5cc39bb0u);
#if CPU414_K % 300 == 150
    cpuBatch413(150000,0x9a0c6e47u);
#endif
}
#endif
#if LOAD413 & 4
static DWORD block413[131072];
static void file413(DWORD index) {
    static HANDLE h;
    if (!h) h=CreateFileA("stream.bin",GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
    DWORD offset=((index*17)&255)*sizeof block413, n=0;
    if (h==INVALID_HANDLE_VALUE || SetFilePointer(h,offset,NULL,FILE_BEGIN)!=offset ||
        !ReadFile(h,block413,sizeof block413,&n,NULL) || n!=sizeof block413) ExitProcess(42);
    for (unsigned i=0;i<131072;i+=1024)
        if (block413[i]!=offset+4*i) ExitProcess(43);
    if (block413[131071]!=offset+sizeof block413-4) ExitProcess(44);
}
#endif
#if LOAD413 & 1
#define TRY413(fn) do { if (FAILED(fn)) ExitProcess(45); } while(0)
static IDirect3DVertexShader9 *gridVS,*mainVS;
static IDirect3DPixelShader9 *gridPS,*mainPS;
static IDirect3DVertexDeclaration9 *gridLayout,*mainLayout;
static IDirect3DTexture9 *layers[2];
// SM3 pass-through position and texture coordinates. Multiply two texture samples.
static const DWORD vs413[]={
    D3DVS_VERSION(3,0),
    0x0200001f,0x80000000,0x900f0000, 0x0200001f,0x80000005,0x90030001,
    0x0200001f,0x80000000,0xe00f0000, 0x0200001f,0x80000005,0xe0030001,
    0x02000001,0xe00f0000,0x90e40000, 0x02000001,0xe0030001,0x90e40001,0xffff
};
static const DWORD ps413[]={
    D3DPS_VERSION(3,0),
    0x0200001f,0x80000005,0x90030000,
    0x0200001f,0x90000000,0xa00f0800, 0x0200001f,0x90000000,0xa00f0801,
    0x03000042,0x800f0000,0x90e40000,0xa0e40800,
    0x03000042,0x800f0001,0x90e40000,0xa0e40801,
    0x03000005,0x800f0800,0x80e40000,0x80e40001,0xffff
};
static void setup413(IDirect3DDevice9 *d,IDirect3DVertexDeclaration9 *layout0,
                     IDirect3DVertexShader9 *v,IDirect3DPixelShader9 *p) {
    static const D3DVERTEXELEMENT9 fmt[]={
        {0,0,D3DDECLTYPE_FLOAT4,0,D3DDECLUSAGE_POSITION,0},
        {0,16,D3DDECLTYPE_FLOAT2,0,D3DDECLUSAGE_TEXCOORD,0}, D3DDECL_END()
    };
    mainVS=v; mainPS=p; mainLayout=layout0;
    TRY413(IDirect3DDevice9_CreateVertexDeclaration(d,fmt,&gridLayout));
    TRY413(IDirect3DDevice9_CreateVertexShader(d,vs413,&gridVS));
    TRY413(IDirect3DDevice9_CreatePixelShader(d,ps413,&gridPS));
    for(unsigned s=0;s<2;s++) {
        D3DLOCKED_RECT rect;
        TRY413(IDirect3DDevice9_CreateTexture(d,256,256,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&layers[s],NULL));
        TRY413(IDirect3DTexture9_LockRect(layers[s],0,&rect,NULL,0));
        for(unsigned y=0;y<256;y++){
            DWORD *row=(DWORD*)((BYTE*)rect.pBits+y*rect.Pitch);
            for(unsigned x=0;x<256;x++)
                row[x]=s? (y<128?0xffffffff:0xff909090) : (x<128?0xff38e4ce:0xffffcc50);
        }
        TRY413(IDirect3DTexture9_UnlockRect(layers[s],0));
        TRY413(IDirect3DDevice9_SetTexture(d,s,(IDirect3DBaseTexture9*)layers[s]));
    }
}

typedef struct { float x,y,z,w,u,v; } Point413;
static Point413 row413[32*18];
static void grid413(IDirect3DDevice9 *d) {
    static const BYTE faces[18]={0,1,2,0,2,3, 3,2,5,3,5,4, 2,1,6,2,6,5};
    TRY413(IDirect3DDevice9_SetVertexDeclaration(d,gridLayout));
    TRY413(IDirect3DDevice9_SetVertexShader(d,gridVS));
    TRY413(IDirect3DDevice9_SetPixelShader(d,gridPS));
    for (int j=0;j<16;j++) {
        for(int i=0;i<32;i++){
            float x=(i*20+10-320)/320.f;
            float y=(240-(j*22+61))/240.f;
            int phase=(frame+3*i+5*j)&31;
            float h=(6+(phase<16?phase:31-phase)*.4f)/240.f;
            float a=9/320.f,b=4/240.f;
            const float xy[7][2]={{x,y+b},{x+a,y},{x,y-b},{x-a,y},{x-a,y-h},{x,y-b-h},{x+a,y-h}};
            for(int k=0;k<18;k++) {
                int n=faces[k];
                Point413 *o=&row413[i*18+k];
                o->x=xy[n][0]; o->y=xy[n][1]; o->z=n<4?.3f:.5f; o->w=1;
                o->u=k<6?0.25f:0.75f; o->v=k<12?0.25f:0.75f;
            }
        }
        for(int i=0;i<32;i+=4)
            TRY413(IDirect3DDevice9_DrawPrimitiveUP(d,D3DPT_TRIANGLELIST,4*6,row413+i*18,sizeof(Point413)));
    }
    TRY413(IDirect3DDevice9_SetVertexDeclaration(d,mainLayout));
    TRY413(IDirect3DDevice9_SetVertexShader(d,mainVS));
    TRY413(IDirect3DDevice9_SetPixelShader(d,mainPS));
}
#endif
