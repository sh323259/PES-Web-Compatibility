/* SPDX-License-Identifier: MIT
 * Synthetic CTAB and texture sampling probe. The VS maps a full screen quad
 * to the middle 75% of the viewport, preserving its original UVs. */
#include <d3dx9.h>
#include <xinput.h>
typedef DWORD (WINAPI *PadState)(DWORD, XINPUT_STATE *);
static PadState readPad;

static const float quad[][4] = {
    {-1,1,0.5f,1}, {1,1,0.5f,1}, {-1,-1,0.5f,1}, {1,-1,0.5f,1}
};
static ID3DXConstantTable *colors;
static D3DXHANDLE tint;
static IDirect3DTexture9 *texture;
#ifdef SAMPLE_FILTERS
static IDirect3DTexture9 *smooth;
static void upload_tiles(IDirect3DDevice9 *d, IDirect3DTexture9 **output, DWORD filter) {
    /* Four constant BC1 blocks. The 2x2 crop straddles all four blocks. */
    static const DWORD blocks[] = {0x241f,0, 0x07f0,0, 0xfa08,0, 0xfe80,0};
    RECT rect = {3,3,5,5};
    IDirect3DSurface9 *surface;
    if (FAILED(D3DXCreateTexture(d,8,8,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,output)) ||
        FAILED(IDirect3DTexture9_GetSurfaceLevel(*output,0,&surface)) ||
        FAILED(D3DXLoadSurfaceFromMemory(surface,NULL,NULL,blocks,D3DFMT_DXT1,
            16,NULL,&rect,filter,0))) ExitProcess(25);
    IDirect3DSurface9_Release(surface);
}
#endif

static ID3DXBuffer *shader(const char *src, UINT n, BOOL vs, ID3DXConstantTable **table) {
    ID3DXBuffer *code = NULL;
    D3DXCONSTANTTABLE_DESC desc;
    if (FAILED(D3DXCompileShader(src,n,NULL,NULL,"paint",vs ? "vs_3_0":"ps_3_0",
        0,&code,NULL,table)) || !code || !*table) ExitProcess(21);
    if (FAILED(ID3DXConstantTable_GetDesc(*table,&desc)) ||
        desc.Constants != (vs ? 1 : 2) ||
        desc.Version != (vs ? D3DVS_VERSION(3,0) : D3DPS_VERSION(3,0))) ExitProcess(22);
    return code;
}

static void setup_sample(IDirect3DDevice9 *d, IDirect3DVertexShader9 **vs, IDirect3DPixelShader9 **ps) {
    static const char invalid[] = "float4 paint():COLOR0{return missing_name;}";
    static const char position[] =
        "float4x4 scale;"
        "float4 paint(float4 p:POSITION0, out float2 uv:TEXCOORD0):POSITION0 {"
        "uv=p.xy*float2(0.5,-0.5)+0.5;return mul(p,scale);}";
    static const char fragment[] =
        "sampler2D tiles : register(s0);float4 tint;"
        "float4 paint(float2 uv:TEXCOORD0):COLOR0{return tex2D(tiles,uv)*tint;}";
    HMODULE pad = LoadLibraryA("xinput1_3.dll");
    if (pad) readPad = (PadState)GetProcAddress(pad, MAKEINTRESOURCEA(2));
    ID3DXBuffer *bad = NULL, *error = NULL;
    if (SUCCEEDED(D3DXCompileShader(invalid,sizeof invalid-1,NULL,NULL,"paint","ps_3_0",
        0,&bad,&error,NULL)) || bad || !error || ID3DXBuffer_GetBufferSize(error)<2) ExitProcess(20);
    ID3DXBuffer_Release(error);
    ID3DXConstantTable *transform;
    ID3DXBuffer *v = shader(position,sizeof position-1,TRUE,&transform);
    ID3DXBuffer *p = shader(fragment,sizeof fragment-1,FALSE,&colors);
    if (FAILED(IDirect3DDevice9_CreateVertexShader(d,ID3DXBuffer_GetBufferPointer(v),vs)) ||
        FAILED(IDirect3DDevice9_SetVertexShader(d,*vs)) ||
        FAILED(IDirect3DDevice9_CreatePixelShader(d,ID3DXBuffer_GetBufferPointer(p),ps)) ||
        FAILED(IDirect3DDevice9_SetPixelShader(d,*ps))) ExitProcess(23);
    ID3DXBuffer_Release(v);
    ID3DXBuffer_Release(p);
    D3DXHANDLE scale = ID3DXConstantTable_GetConstantByName(transform,NULL,"scale");
    D3DXHANDLE tiles = ID3DXConstantTable_GetConstantByName(colors,NULL,"tiles");
    tint = ID3DXConstantTable_GetConstantByName(colors,NULL,"tint");
    static const D3DXMATRIX matrix = {{.75f,0,0,0, 0,.75f,0,0, 0,0,1,0, 0,0,0,1}};
    if (!scale || !tiles || !tint || ID3DXConstantTable_GetSamplerIndex(colors,tiles)!=0 ||
        FAILED(ID3DXConstantTable_SetMatrix(transform,d,scale,&matrix))) ExitProcess(24);
    ID3DXConstantTable_Release(transform);
#ifdef SAMPLE_FILTERS
    upload_tiles(d,&texture,D3DX_FILTER_POINT);
    upload_tiles(d,&smooth,D3DX_FILTER_LINEAR | D3DX_FILTER_MIRROR);
#else
    static const DWORD pixels[] = {0xff2080e0,0xff20d080,0xfff06040,0xffe0c040};
    RECT rect = {0,0,2,2};
    IDirect3DSurface9 *surface;
    if (FAILED(D3DXCreateTexture(d,2,2,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&texture)) ||
        FAILED(IDirect3DTexture9_GetSurfaceLevel(texture,0,&surface)) ||
        FAILED(D3DXLoadSurfaceFromMemory(surface,NULL,NULL,pixels,D3DFMT_A8R8G8B8,
            8,NULL,&rect,D3DX_FILTER_NONE,0))) ExitProcess(25);
    IDirect3DSurface9_Release(surface);
#endif
    if (FAILED(IDirect3DDevice9_SetTexture(d,0,(IDirect3DBaseTexture9*)texture)) ||
        FAILED(IDirect3DDevice9_SetSamplerState(d,0,D3DSAMP_MINFILTER,D3DTEXF_POINT)) ||
        FAILED(IDirect3DDevice9_SetSamplerState(d,0,D3DSAMP_MAGFILTER,D3DTEXF_POINT))) ExitProcess(26);
}

static HRESULT draw_sample(IDirect3DDevice9 *d, BOOL pressed) {
#ifdef SAMPLE_FILTERS
    if (FAILED(IDirect3DDevice9_SetTexture(d,0,(IDirect3DBaseTexture9*)(pressed ? smooth : texture))))
        return E_FAIL;
    D3DXVECTOR4 color = {1,1,1,1};
#else
    XINPUT_STATE pad;
    WORD keys = readPad && readPad(0,&pad)==ERROR_SUCCESS ? pad.Gamepad.wButtons : 0;
    float level = pressed || (keys & XINPUT_GAMEPAD_A) ? .5f : 1;
    D3DXVECTOR4 color = {(keys & XINPUT_GAMEPAD_B) ? 0 : level,level,level,1};
#endif
    HRESULT hr = ID3DXConstantTable_SetVector(colors,d,tint,&color);
    if (FAILED(hr)) return hr;
    return IDirect3DDevice9_DrawPrimitiveUP(d,D3DPT_TRIANGLESTRIP,2,quad,sizeof quad[0]);
}
