/* SPDX-License-Identifier: MIT
 * Low-poly lighthouse. All geometry, textures and shaders are generated here.
 * Hold C / Z / L / G / T / A / S to change one rendering variable at a time. M orbits the camera.
 */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <d3dx9.h>

#define CHECK(x) do { if (FAILED(x)) ExitProcess(__LINE__); } while (0)
#define STATE(k,v) CHECK(IDirect3DDevice9_SetRenderState(d,D3DRS_##k,v))
#define HELD(k) (GetAsyncKeyState(k)&0x8000)

typedef struct { float x,y,z; } P;
typedef struct { P pos,normal; float rgb[4],uv[2]; } Vertex;
static Vertex mesh[6000];
static UINT count, opaque;
static const float circle[] = {1,.8660254f,.5f,0,-.5f,-.8660254f,-1,-.8660254f,-.5f,0,.5f,.8660254f};
static IDirect3DDevice9 *d;
static ID3DXConstantTable *vt,*pt;
static D3DXHANDLE camera,controls;
static IDirect3DTexture9 *tex[2];
static const D3DVERTEXELEMENT9 layout[] = {
    {0,0,D3DDECLTYPE_FLOAT3,0,D3DDECLUSAGE_POSITION,0},
    {0,12,D3DDECLTYPE_FLOAT3,0,D3DDECLUSAGE_NORMAL,0},
    {0,24,D3DDECLTYPE_FLOAT4,0,D3DDECLUSAGE_COLOR,0},
    {0,40,D3DDECLTYPE_FLOAT2,0,D3DDECLUSAGE_TEXCOORD,0}, D3DDECL_END()
};
static void put(P p,P n,DWORD color,float a) {
    if (count>=sizeof mesh/sizeof mesh[0]) ExitProcess(80);
    Vertex *v=&mesh[count++];
    v->pos=p; v->normal=n;
    v->rgb[0]=((color>>16)&255)/255.f; v->rgb[1]=((color>>8)&255)/255.f;
    v->rgb[2]=(color&255)/255.f; v->rgb[3]=a;
    v->uv[0]=p.x*.4f+p.z*.23f; v->uv[1]=p.z*.36f-p.y*.5f;
}
static void tri(P a,P b,P c,P n,DWORD color,float alpha) {
    put(a,n,color,alpha); put(b,n,color,alpha); put(c,n,color,alpha);
}
static P ring(float x,float y,float z,float radius,int i) {
    return (P){x+radius*circle[i%12],y,z+radius*circle[(i+9)%12]};
}
static void band(float x,float z,float base,float top,float lo,float hi,DWORD color) {
    for (int i=0;i<12;i++) {
        P a=ring(x,base,z,lo,i), b=ring(x,base,z,lo,i+1);
        P c=ring(x,top,z,hi,i+1), e=ring(x,top,z,hi,i);
        P n={(circle[i]+circle[(i+1)%12])*.5f,(lo-hi)/(top-base),
            (circle[(i+9)%12]+circle[(i+10)%12])*.5f};
        tri(a,b,c,n,color,1);
        if (hi>0) tri(a,c,e,n,color,1);
    }
}
static void disc(float x,float z,float y,float r,DWORD color,float alpha,float stretch) {
    P o={x,y,z}, up={0,1,0};
    for (int i=0;i<12;i++) {
        P a=ring(x,y,z,r,i), b=ring(x,y,z,r,i+1);
        a.x=x+(a.x-x)*stretch; b.x=x+(b.x-x)*stretch;
        tri(o,a,b,up,color,alpha);
    }
}
static void tree(float x,float z,float h) {
    band(x,z,0,.4f*h,.075f*h,.06f*h,0x864424);
    band(x,z,.24f*h,.78f*h,.31f*h,0,0x167366);
    band(x,z,.48f*h,h,.24f*h,0,0x39aa78);
}
static void build(void) {
    /* Draw the top and sea last so that disabling depth has a visible consequence. */
    band(0,0,0,1.4f,.79f,.64f,0xfff1ce);
    /* Recess and brass portholes on the front of the tower. */
    band(.39f,-.61f,0,.86f,.195f,.18f,0x25354a);
    disc(.39f,-.61f,.86f,.18f,0x213e4c,1,1);
    band(.31f,-.45f,2.45f,2.77f,.091f,.076f,0x27334e);
    band(0,0,1.4f,2.22f,.64f,.55f,0xf74c37);
    band(0,0,2.22f,3.02f,.55f,.47f,0xfff1ce);
    band(0,0,3.02f,3.18f,.79f,.79f,0x26324a);
    disc(0,0,3.18f,.79f,0x40536a,1,1);
    for (int i=0;i<12;i++) {
        P p=ring(0,0,0,.74f,i);
        band(p.x,p.z,3.18f,3.4f,.019f,.019f,0x26324a);
    }
    band(0,0,3.18f,3.88f,.48f,.48f,0xffc242);
    for (int i=0;i<12;i+=2) {
        P p=ring(0,0,0,.49f,i);
        band(p.x,p.z,3.18f,3.88f,.045f,.045f,0x26324a);
    }
    band(0,0,3.88f,4.42f,.75f,0,0xf74c37);
    band(0,0,4.32f,4.69f,.055f,.035f,0x26324a);
    tree(-1.7f,-.4f,1.6f); tree(-1.3f,-1.31f,1.1f);
    tree(-1.9f,.74f,1.82f); tree(1.8f,.43f,1.4f); tree(1.5f,1.5f,1.05f);
    band(0,0,-1.16f,-.16f,3.16f,2.78f,0x927164);
    band(0,0,-.16f,0,2.82f,2.74f,0x7bb653);
    disc(0,0,0,2.74f,0x98d55d,1,1);
    band(0,0,-1.6f,-.95f,4.3f,4.3f,0x106892);
    for (int i=0;i<12;i++) {
        P p=ring(0,0,0,i%2?3.87f:3.46f,i);
        disc(p.x,p.z,-.938f,.035f,0xc2ffff,1,5);
    }
    band(1,-3.33f,-.96f,-.61f,.255f,.136f,0x6f7884);
    disc(1,-3.33f,-.61f,.136f,0x92969f,1,1);
    band(.57f,-3.49f,-.96f,-.76f,.13f,.072f,0x687382);
    disc(.57f,-3.49f,-.76f,.072f,0x92969f,1,1);
    disc(0,0,-.95f,4.3f,0x27c2cf,1,1);
    opaque=count;
    /* Stylized ground shadows, deliberately disjoint translucent geometry. */
    disc(.72f,0,.012f,.64f,0x12294a,.48f,2.45f);
    disc(-1.38f,-.4f,.012f,.32f,0x12294a,.48f,1.8f);
    disc(-1.04f,-1.31f,.012f,.27f,0x12294a,.48f,1.65f);
    disc(-1.53f,.74f,.012f,.35f,0x12294a,.48f,1.8f);
    disc(1.83f,1.5f,.012f,.27f,0x12294a,.48f,1.48f);
}

static ID3DXBuffer *compile(const char *src,UINT n,const char *stage,ID3DXConstantTable **table) {
    ID3DXBuffer *blob=NULL,*error=NULL;
    HRESULT hr=D3DXCompileShader(src,n,NULL,NULL,"main",stage,0,&blob,&error,table);
    if (error) {
        OutputDebugStringA(ID3DXBuffer_GetBufferPointer(error));
        ID3DXBuffer_Release(error);
    }
    if (FAILED(hr)||!blob||!*table) ExitProcess(81);
    return blob;
}
static void shaders(void) {
    static const char vs[] =
        "float4x4 camera;"
        "float4 main(float3 p:POSITION,float3 n:NORMAL,float4 c:COLOR0,float2 t:TEXCOORD0,"
        "out float3 normal:TEXCOORD0,out float4 color:TEXCOORD1,out float2 uv:TEXCOORD2):POSITION{"
        "normal=n;color=c;uv=t;return mul(float4(p,1),camera);}";
    static const char ps[] =
        "sampler2D grain:register(s0);sampler2D pattern:register(s1);float4 controls;"
        "float4 main(float3 normal:TEXCOORD0,float4 color:TEXCOORD1,float2 uv:TEXCOORD2):COLOR0{"
        "float light=saturate(dot(normalize(normal),float3(-0.55,0.77,-0.32)));"
        "float3 shade=lerp(float3(0.47,0.55,0.7),float3(1.16,1.1,0.98),light);"
        "float3 base=lerp(1,tex2D(grain,uv).rgb,controls.z)*color.rgb;"
        "float3 mark=tex2D(pattern,uv*0.5).rgb;"
        "return float4(base*lerp(1,shade,controls.x)*lerp(1,mark,controls.y),color.a);}";
    IDirect3DVertexDeclaration9 *decl;
    IDirect3DVertexShader9 *v;
    IDirect3DPixelShader9 *p;
    CHECK(IDirect3DDevice9_CreateVertexDeclaration(d,layout,&decl));
    CHECK(IDirect3DDevice9_SetVertexDeclaration(d,decl));
    ID3DXBuffer *a=compile(vs,sizeof vs-1,"vs_3_0",&vt);
    ID3DXBuffer *b=compile(ps,sizeof ps-1,"ps_3_0",&pt);
    camera=ID3DXConstantTable_GetConstantByName(vt,NULL,"camera");
    controls=ID3DXConstantTable_GetConstantByName(pt,NULL,"controls");
    D3DXHANDLE s0=ID3DXConstantTable_GetConstantByName(pt,NULL,"grain");
    D3DXHANDLE s1=ID3DXConstantTable_GetConstantByName(pt,NULL,"pattern");
    if (!camera||!controls||!s0||!s1||ID3DXConstantTable_GetSamplerIndex(pt,s0)!=0||
        ID3DXConstantTable_GetSamplerIndex(pt,s1)!=1) ExitProcess(82);
    CHECK(IDirect3DDevice9_CreateVertexShader(d,ID3DXBuffer_GetBufferPointer(a),&v));
    CHECK(IDirect3DDevice9_CreatePixelShader(d,ID3DXBuffer_GetBufferPointer(b),&p));
    CHECK(IDirect3DDevice9_SetVertexShader(d,v));
    CHECK(IDirect3DDevice9_SetPixelShader(d,p));
    ID3DXBuffer_Release(a); ID3DXBuffer_Release(b);
    IDirect3DVertexShader9_Release(v); IDirect3DPixelShader9_Release(p);
    IDirect3DVertexDeclaration9_Release(decl);
}
static void textures(void) {
    static DWORD pixels[16*16];
    RECT rect={0,0,16,16};
    for (int s=0;s<2;s++) {
        for (int i=0;i<256;i++) {
            DWORD gray=239+((i*73+i/16*5)&15);
            pixels[i]=s ? (((i%16+i/16)%8<2)?0xffb4ddf8:0xffffffff) : 0xff000000|gray*0x10101;
        }
        IDirect3DSurface9 *surface;
        CHECK(D3DXCreateTexture(d,16,16,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&tex[s]));
        CHECK(IDirect3DTexture9_GetSurfaceLevel(tex[s],0,&surface));
        CHECK(D3DXLoadSurfaceFromMemory(surface,NULL,NULL,pixels,D3DFMT_A8R8G8B8,64,NULL,&rect,1,0));
        IDirect3DSurface9_Release(surface);
        CHECK(IDirect3DDevice9_SetTexture(d,s,(IDirect3DBaseTexture9*)tex[s]));
        CHECK(IDirect3DDevice9_SetSamplerState(d,s,D3DSAMP_MAGFILTER,D3DTEXF_LINEAR));
        CHECK(IDirect3DDevice9_SetSamplerState(d,s,D3DSAMP_MINFILTER,D3DTEXF_LINEAR));
    }
}
#ifndef STREAM_GEOMETRY
static IDirect3DVertexBuffer9 *geometry;

static void upload_geometry(void) {
    UINT bytes=count*sizeof(Vertex);
    void *dst=NULL;
    CHECK(IDirect3DDevice9_CreateVertexBuffer(d,bytes,D3DUSAGE_WRITEONLY,0,
        D3DPOOL_MANAGED,&geometry,NULL));
    CHECK(IDirect3DVertexBuffer9_Lock(geometry,0,bytes,&dst,0));
    for (UINT i=0;i<bytes;i++) ((BYTE*)dst)[i]=((const BYTE*)mesh)[i];
    CHECK(IDirect3DVertexBuffer9_Unlock(geometry));
    CHECK(IDirect3DDevice9_SetStreamSource(d,0,geometry,0,sizeof(Vertex)));
}
#endif

static void draw_batch(UINT start,UINT vertices) {
#ifdef STREAM_GEOMETRY
    CHECK(IDirect3DDevice9_DrawPrimitiveUP(d,D3DPT_TRIANGLELIST,vertices/3,mesh+start,sizeof(Vertex)));
#else
    CHECK(IDirect3DDevice9_DrawPrimitive(d,D3DPT_TRIANGLELIST,start,vertices/3));
#endif
}

static void render(void) {
    float side=HELD('C') ? -.6f : .6f, front=.8f;
    if (HELD('M')) {
        /* Orbit without libm. Rational unit-circle parameterization. */
        static unsigned step;
        unsigned phase=step++%360;
        float t=((int)(phase<180?phase:360-phase)-90)/270.f;
        side=2*t/(1+t*t);
        front=(1-t*t)/(1+t*t);
    }
    float fx=-.916515f*side, fz=.916515f*front;
    D3DXMATRIX m={{1.68f*front,-2.24f*.4f*side,fx,fx,
        0,2.24f*.916515f,-.4f,-.4f,
        1.68f*side,2.24f*.4f*front,fz,fz,
        0,-2.24f*.916515f*.24f,11.096f,12.096f}};
    D3DXVECTOR4 params={HELD('L')?0:1,HELD('T')?0:1,HELD('G')?0:1,0};
    CHECK(ID3DXConstantTable_SetMatrix(vt,d,camera,&m));
    CHECK(ID3DXConstantTable_SetVector(pt,d,controls,&params));
    STATE(ZENABLE,HELD('Z')?FALSE:TRUE);
    STATE(ZWRITEENABLE,TRUE);
    STATE(ALPHABLENDENABLE,FALSE);
    CHECK(IDirect3DDevice9_Clear(d,0,NULL,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xffc5e7ef,1,0));
    CHECK(IDirect3DDevice9_BeginScene(d));
    draw_batch(0,opaque);
    if (!HELD('S')) {
        STATE(ZWRITEENABLE,FALSE);
        STATE(ALPHABLENDENABLE,HELD('A')?FALSE:TRUE);
        draw_batch(opaque,count-opaque);
    }
    CHECK(IDirect3DDevice9_EndScene(d));
    CHECK(IDirect3DDevice9_Present(d,NULL,NULL,NULL,NULL));
}
static LRESULT CALLBACK handle(HWND h,UINT msg,WPARAM w,LPARAM l) {
    if (msg==WM_DESTROY) { PostQuitMessage(0); return 0; }
    return DefWindowProcA(h,msg,w,l);
}
void start(void) {
    static WNDCLASSA wc;
    static D3DPRESENT_PARAMETERS pp;
    MSG msg;
    wc.lpfnWndProc=handle; wc.hInstance=GetModuleHandleA(NULL); wc.lpszClassName="Coast";
    if (!RegisterClassA(&wc)) ExitProcess(1);
    HWND h=CreateWindowExA(0,"Coast","Coast",WS_POPUP|WS_VISIBLE,0,0,640,480,NULL,NULL,wc.hInstance,NULL);
    IDirect3D9 *api=Direct3DCreate9(D3D_SDK_VERSION);
    if (!h||!api) ExitProcess(2);
    pp.Windowed=TRUE; pp.hDeviceWindow=h; pp.BackBufferWidth=640; pp.BackBufferHeight=480;
    pp.BackBufferCount=1; pp.SwapEffect=D3DSWAPEFFECT_DISCARD;
    pp.EnableAutoDepthStencil=TRUE; pp.AutoDepthStencilFormat=D3DFMT_D24S8;
    CHECK(IDirect3D9_CreateDevice(api,0,D3DDEVTYPE_HAL,h,D3DCREATE_HARDWARE_VERTEXPROCESSING,&pp,&d));
    D3DVIEWPORT9 view={0,0,640,480,0,1};
    CHECK(IDirect3DDevice9_SetViewport(d,&view));
    STATE(CULLMODE,D3DCULL_NONE); STATE(ZFUNC,D3DCMP_LESSEQUAL);
    STATE(SRCBLEND,D3DBLEND_SRCALPHA); STATE(DESTBLEND,D3DBLEND_INVSRCALPHA);
    build(); shaders(); textures();
#ifndef STREAM_GEOMETRY
    upload_geometry();
#endif
    for (;;) {
        while (PeekMessageA(&msg,NULL,0,0,PM_REMOVE)) {
            if (msg.message==WM_QUIT) goto done;
            TranslateMessage(&msg); DispatchMessageA(&msg);
        }
        if (HELD(VK_ESCAPE)) break;
        render();
        Sleep(1);
    }
done:
#ifndef STREAM_GEOMETRY
    IDirect3DVertexBuffer9_Release(geometry);
#endif
    ID3DXConstantTable_Release(vt); ID3DXConstantTable_Release(pt);
    for (int i=0;i<2;i++) IDirect3DTexture9_Release(tex[i]);
    IDirect3DDevice9_Release(d); IDirect3D9_Release(api);
    ExitProcess(0);
}
