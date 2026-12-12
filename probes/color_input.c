/* SPDX-License-Identifier: MIT
 * Standalone Win32 / Direct3D 9 probe. No external assets or CRT needed.
 * Hold Space to switch from blue to orange. Escape exits.
 */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#ifdef SAMPLE_TEXTURE
#include "sample.h"
#endif
#ifdef RUNTIME_HLSL
#include <d3dx9.h>
static ID3DXBuffer *compile(const char *source, UINT n, const char *profile) {
    ID3DXBuffer *code = NULL;
    HRESULT hr = D3DXCompileShader(source, n, NULL, NULL, "paint", profile,
                                   0, &code, NULL, NULL);
    if (FAILED(hr) || !code || ID3DXBuffer_GetBufferSize(code) < 8) ExitProcess(13);
    return code;
}
#endif

#ifdef DRAW_SM3
/* vs_3_0: dcl_position v0; dcl_position o0; mov o0, v0.
 * ps_3_0: mov oC0, c0. The application updates c0 on each frame. */
static const DWORD vs[] = {
    D3DVS_VERSION(3, 0),
    0x0200001f, 0x80000000, 0x900f0000,
    0x0200001f, 0x80000000, 0xe00f0000,
    0x02000001, 0xe00f0000, 0x90e40000, 0x0000ffff
};
static const DWORD ps[] = {
    D3DPS_VERSION(3, 0),
    0x02000001, 0x800f0800, 0xa0e40000, 0x0000ffff
};
static const D3DVERTEXELEMENT9 layout[] = {
    {0, 0, D3DDECLTYPE_FLOAT4, D3DDECLMETHOD_DEFAULT, D3DDECLUSAGE_POSITION, 0},
    D3DDECL_END()
};
static const float vertices[][4] = {
    {0, 0.8f, 0.5f, 1}, {0.8f, -0.8f, 0.5f, 1}, {-0.8f, -0.8f, 0.5f, 1}
};
static const float blue[] = {32.f/255, 96.f/255, 224.f/255, 1};
static const float orange[] = {1, 128.f/255, 32.f/255, 1};
#endif

static LRESULT CALLBACK handle(HWND window, UINT msg, WPARAM key, LPARAM param) {
    if (msg == WM_DESTROY) {
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcA(window, msg, key, param);
}

void start(void) {
    static WNDCLASSA wc;
    static D3DPRESENT_PARAMETERS params;
    static D3DCAPS9 caps;
    MSG msg;
    IDirect3DDevice9 *device = NULL;
    wc.lpfnWndProc = handle;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "ColorProbe";
    if (!RegisterClassA(&wc)) ExitProcess(1);
    HWND window = CreateWindowExA(0, wc.lpszClassName, "Color input",
        WS_POPUP | WS_VISIBLE, 0, 0, 640, 480, NULL, NULL, wc.hInstance, NULL);
    if (!window) ExitProcess(2);
    IDirect3D9 *api = Direct3DCreate9(D3D_SDK_VERSION);
    if (!api) ExitProcess(3);
    params.Windowed = TRUE;
    params.hDeviceWindow = window;
    params.BackBufferWidth = 640;
    params.BackBufferHeight = 480;
    params.BackBufferCount = 1;
    params.SwapEffect = D3DSWAPEFFECT_DISCARD;
#ifdef DRAW_SM3
    DWORD flags = D3DCREATE_HARDWARE_VERTEXPROCESSING;
#else
    DWORD flags = D3DCREATE_SOFTWARE_VERTEXPROCESSING;
#endif
    if (FAILED(IDirect3D9_CreateDevice(api, 0, D3DDEVTYPE_HAL, window,
        flags, &params, &device))) ExitProcess(4);
    /* Magenta means the device did not report both shader versions >= 3.0. */
    BOOL sm3 = SUCCEEDED(IDirect3DDevice9_GetDeviceCaps(device, &caps))
        && caps.VertexShaderVersion >= D3DVS_VERSION(3, 0)
        && caps.PixelShaderVersion >= D3DPS_VERSION(3, 0);
#ifdef DRAW_SM3
    IDirect3DVertexShader9 *vertex;
    IDirect3DPixelShader9 *pixel;
    IDirect3DVertexDeclaration9 *decl;
    if (!sm3) ExitProcess(7);
    D3DVIEWPORT9 view = {0, 0, 640, 480, 0, 1};
    if (FAILED(IDirect3DDevice9_SetViewport(device, &view)) ||
        FAILED(IDirect3DDevice9_SetRenderState(device, D3DRS_ZENABLE, FALSE)) ||
        FAILED(IDirect3DDevice9_SetRenderState(device, D3DRS_CULLMODE, D3DCULL_NONE)))
        ExitProcess(12);
    if (FAILED(IDirect3DDevice9_CreateVertexDeclaration(device, layout, &decl)) ||
        FAILED(IDirect3DDevice9_SetVertexDeclaration(device, decl))) ExitProcess(8);
#ifdef SAMPLE_TEXTURE
    setup_sample(device, &vertex, &pixel);
#elif defined(RUNTIME_HLSL)
    static const char position[] = "float4 paint(float4 p:POSITION0):POSITION{return p*float4(1,1,1,1);}";
    static const char cold[] = "float4 paint():COLOR0{return float4(0.12549,0.37647,0.87843,1);}";
    static const char hot[] = "float4 paint():COLOR0{return float4(0.5,0.25,0,1)+float4(0.5,0.25196,0.12549,0);}";
    static const char unsupported[] = "float4 paint():COLOR0{return unknown_variable;}";
    ID3DXBuffer *bad = NULL;
    if (SUCCEEDED(D3DXCompileShader(unsupported,sizeof unsupported - 1,NULL,NULL,
        "paint","ps_3_0",0,&bad,NULL,NULL)) || bad) ExitProcess(14);
    ID3DXBuffer *v = compile(position, sizeof position-1, "vs_3_0");
    ID3DXBuffer *p = compile(cold, sizeof cold-1, "ps_3_0");
    ID3DXBuffer *q = compile(hot, sizeof hot-1, "ps_3_0");
    IDirect3DPixelShader9 *alternate;
    if (FAILED(IDirect3DDevice9_CreateVertexShader(device, ID3DXBuffer_GetBufferPointer(v), &vertex)) ||
        FAILED(IDirect3DDevice9_SetVertexShader(device, vertex)) ||
        FAILED(IDirect3DDevice9_CreatePixelShader(device, ID3DXBuffer_GetBufferPointer(p), &pixel)) ||
        FAILED(IDirect3DDevice9_CreatePixelShader(device, ID3DXBuffer_GetBufferPointer(q), &alternate)))
        ExitProcess(15);
    ID3DXBuffer_Release(v);
    ID3DXBuffer_Release(p);
    ID3DXBuffer_Release(q);
#else
    if (FAILED(IDirect3DDevice9_CreateVertexShader(device, vs, &vertex)) ||
        FAILED(IDirect3DDevice9_SetVertexShader(device, vertex))) ExitProcess(9);
    if (FAILED(IDirect3DDevice9_CreatePixelShader(device, ps, &pixel)) ||
        FAILED(IDirect3DDevice9_SetPixelShader(device, pixel))) ExitProcess(10);
#endif
#endif
    for (;;) {
        while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) goto done;
            TranslateMessage(&msg);
            DispatchMessageA(&msg);
        }
        if (GetAsyncKeyState(VK_ESCAPE) & 0x8000) break;
        BOOL pressed = GetAsyncKeyState(VK_SPACE) & 0x8000;
#ifdef DRAW_SM3
        D3DCOLOR color = 0xff101820;
#else
        D3DCOLOR color = pressed ? 0xffff8020 : (sm3 ? 0xff2060e0 : 0xffff00ff);
#endif
        if (FAILED(IDirect3DDevice9_Clear(device, 0, NULL, D3DCLEAR_TARGET,
            color, 1.0f, 0))) ExitProcess(5);
#ifdef DRAW_SM3
        if (FAILED(IDirect3DDevice9_BeginScene(device)) ||
#ifdef SAMPLE_TEXTURE
            FAILED(draw_sample(device, pressed)) ||
#else
#ifdef RUNTIME_HLSL
            FAILED(IDirect3DDevice9_SetPixelShader(device, pressed ? alternate : pixel)) ||
#else
            FAILED(IDirect3DDevice9_SetPixelShaderConstantF(device, 0, pressed ? orange : blue, 1)) ||
#endif
            FAILED(IDirect3DDevice9_DrawPrimitiveUP(device, D3DPT_TRIANGLELIST, 1, vertices, sizeof vertices[0])) ||
#endif
            FAILED(IDirect3DDevice9_EndScene(device))) ExitProcess(11);
#endif
        if (FAILED(IDirect3DDevice9_Present(device, NULL, NULL, NULL, NULL)))
            ExitProcess(6);
        Sleep(16);
    }
done:
#ifdef DRAW_SM3
    IDirect3DVertexDeclaration9_Release(decl);
    IDirect3DVertexShader9_Release(vertex);
    IDirect3DPixelShader9_Release(pixel);
#ifdef SAMPLE_TEXTURE
#ifdef SAMPLE_FILTERS
    IDirect3DTexture9_Release(smooth);
#endif
    ID3DXConstantTable_Release(colors);
    IDirect3DTexture9_Release(texture);
#elif defined(RUNTIME_HLSL)
    IDirect3DPixelShader9_Release(alternate);
#endif
#endif
    IDirect3DDevice9_Release(device);
    IDirect3D9_Release(api);
    ExitProcess(0);
}
