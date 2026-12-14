// SPDX-License-Identifier: MIT
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#include <windows.h>
#include <initguid.h>
#include <ddraw.h>
#include <d3d9.h>
static D3DPRESENT_PARAMETERS params;
static DDCAPS caps;
static D3DADAPTER_IDENTIFIER9 adapter;
static D3DCAPS9 hw;
void start(void) {
    IDirect3D9 *api = Direct3DCreate9(D3D_SDK_VERSION);
    if (!api || FAILED(IDirect3D9_GetAdapterIdentifier(api,0,0,&adapter)) ||
        !adapter.VendorId || !adapter.DeviceId) ExitProcess(1);
    if (FAILED(IDirect3D9_GetDeviceCaps(api,0,D3DDEVTYPE_HAL,&hw)) ||
        hw.PixelShaderVersion < D3DPS_VERSION(3,0)) ExitProcess(2);
    HWND wnd = CreateWindowExW(0,L"STATIC",L"GPU",WS_POPUP|WS_VISIBLE,0,0,640,480,
                               NULL,NULL,GetModuleHandleW(NULL),NULL);
    if (!wnd) ExitProcess(5);
    params.Windowed = TRUE;
    params.hDeviceWindow = wnd;
    params.BackBufferWidth = 640;
    params.BackBufferHeight = 480;
    params.BackBufferCount = 1;
    params.SwapEffect = D3DSWAPEFFECT_DISCARD;
    IDirect3DDevice9 *dev = NULL;
    if (FAILED(IDirect3D9_CreateDevice(api,0,D3DDEVTYPE_HAL,wnd,
        D3DCREATE_SOFTWARE_VERTEXPROCESSING,&params,&dev)) || !dev) ExitProcess(6);
    UINT textureMiB = IDirect3DDevice9_GetAvailableTextureMem(dev) >> 20;
    IDirect3DDevice9_Release(dev);
    IDirect3D9_Release(api);
    IDirectDraw *dd = NULL;
    if (FAILED(DirectDrawCreate(NULL,&dd,NULL)) || !dd) ExitProcess(3);
    caps.dwSize = sizeof(caps);
    if (FAILED(IDirectDraw_GetCaps(dd,&caps,NULL))) ExitProcess(4);
    IDirectDraw7 *dd7 = NULL;
    if (FAILED(IDirectDraw_QueryInterface(dd,&IID_IDirectDraw7,(void**)&dd7)) || !dd7)
        ExitProcess(7);
    DDSCAPS2 request = {0};
    request.dwCaps = DDSCAPS_VIDEOMEMORY;
    DWORD total = 0, available = 0;
    if (FAILED(IDirectDraw7_GetAvailableVidMem(dd7,&request,&total,&available)) ||
        total != caps.dwVidMemTotal || !available || available > total) ExitProcess(8);
    IDirectDraw7_Release(dd7);
    IDirectDraw_Release(dd);
    ExitProcess(0x51000000 | (textureMiB << 12) | (caps.dwVidMemTotal >> 20));
}
