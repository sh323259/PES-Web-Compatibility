/* SPDX-License-Identifier: MIT
 * Independent Win32 service checks. Each 64-pixel strip encodes one result.
 * All files are relative to the synthetic application's virtual directory.
 */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#define DIRECTINPUT_VERSION 0x0800
#include <windows.h>
#include <initguid.h>
#include <dinput.h>
#include <xinput.h>
#include <mmsystem.h>
#include <dsound.h>
#include <d3d9.h>
#ifdef CHECK_WINHTTP
#include <winhttp.h>
/* Keep all imports in the image without opening a network connection. */
static FARPROC volatile httpRefs[] = {
    (FARPROC)WinHttpCloseHandle, (FARPROC)WinHttpConnect, (FARPROC)WinHttpOpen,
    (FARPROC)WinHttpOpenRequest, (FARPROC)WinHttpQueryDataAvailable,
    (FARPROC)WinHttpQueryHeaders, (FARPROC)WinHttpReadData,
    (FARPROC)WinHttpReceiveResponse, (FARPROC)WinHttpSendRequest,
    (FARPROC)WinHttpSetStatusCallback
};
#endif

enum { FAIL = 0xffd63447, OK = 0xff20bc80, ACTIVE = 0xffffa028, ABSENT = 0xff526074 };
static DWORD status[10];
static IDirectInputDevice8A *keyboard;
typedef DWORD (WINAPI *PadState)(DWORD, XINPUT_STATE *);
static PadState readPad;

static void initInput(HWND window) {
    static DIOBJECTDATAFORMAT keys[256];
    static DIDATAFORMAT format = {sizeof(DIDATAFORMAT), sizeof(DIOBJECTDATAFORMAT),
                                   DIDF_RELAXIS, 256, 256, keys};
    for (DWORD i = 0; i < 256; ++i) {
        keys[i].pguid = &GUID_Key;
        keys[i].dwOfs = i;
        keys[i].dwType = DIDFT_BUTTON | DIDFT_MAKEINSTANCE(i) | DIDFT_OPTIONAL;
    }
    IDirectInput8A *di = NULL;
    if (FAILED(DirectInput8Create(GetModuleHandleA(NULL), 0x0800, &IID_IDirectInput8A,
        (void **)&di, NULL)) || !di) return;
    IDirectInputDevice8A *dev = NULL;
    if (FAILED(IDirectInput8_CreateDevice(di, &GUID_SysKeyboard, &dev, NULL)) || !dev) return;
    if (FAILED(IDirectInputDevice8_SetDataFormat(dev, &format)) ||
        FAILED(IDirectInputDevice8_SetCooperativeLevel(dev, window, DISCL_FOREGROUND | DISCL_NONEXCLUSIVE)) ||
        FAILED(IDirectInputDevice8_Acquire(dev))) return;
    keyboard = dev;
}

static void pollInput(void) {
    static BYTE keys[256];
    static XINPUT_STATE state;
    status[0] = FAIL;
    if (keyboard && SUCCEEDED(IDirectInputDevice8_GetDeviceState(keyboard, sizeof keys, keys)))
        status[0] = (keys[DIK_SPACE] & 0x80) ? ACTIVE : OK;
    DWORD rc = readPad ? readPad(0, &state) : ERROR_PROC_NOT_FOUND;
    status[1] = rc == ERROR_DEVICE_NOT_CONNECTED ? ABSENT : rc != ERROR_SUCCESS ? FAIL :
        (state.Gamepad.wButtons & XINPUT_GAMEPAD_A) ? ACTIVE : OK;
}

static BOOL playTone(HWND window) {
    static WAVEFORMATEX format = {WAVE_FORMAT_PCM, 1, 22050, 44100, 2, 16, 0};
    static DSBUFFERDESC desc = {sizeof(DSBUFFERDESC), DSBCAPS_GLOBALFOCUS, 44100, 0, &format};
    IDirectSound8 *ds = NULL;
    IDirectSoundBuffer *buffer = NULL;
    if (FAILED(DirectSoundCreate8(NULL, &ds, NULL)) || !ds ||
        FAILED(IDirectSound8_SetCooperativeLevel(ds, window, DSSCL_NORMAL)) ||
        FAILED(IDirectSound8_CreateSoundBuffer(ds, &desc, &buffer, NULL)) || !buffer) return FALSE;
    void *data;
    DWORD size;
    if (FAILED(IDirectSoundBuffer_Lock(buffer, 0, desc.dwBufferBytes, &data, &size, NULL, NULL, 0))
        || !data || size != desc.dwBufferBytes) return FALSE;
    for (DWORD i = 0; i < size / 2; ++i)
        ((short *)data)[i] = (i % 50 < 25) ? 1800 : -1800;
    if (FAILED(IDirectSoundBuffer_Unlock(buffer, data, size, NULL, 0))) return FALSE;
    return SUCCEEDED(IDirectSoundBuffer_Play(buffer, 0, 0, DSBPLAY_LOOPING));
}

static BOOL readMarker(void) {
    HANDLE file = CreateFileA("marker.dat", GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (file == INVALID_HANDLE_VALUE) return FALSE;
    DWORD n = 0, value = 0;
    BOOL result = ReadFile(file, &value, sizeof value, &n, NULL);
    CloseHandle(file);
    return result && n == sizeof value && value == 0x44332211;
}

static void storage(void) {
    status[5] = readMarker() ? OK : ABSENT;
    HANDLE file = CreateFileA("marker.dat", GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    DWORD n = 0, value = 0x44332211;
    BOOL wrote = WriteFile(file, &value, sizeof value, &n, NULL);
    CloseHandle(file);
    if (wrote && n == sizeof value && readMarker()) status[4] = OK;
}

static void graphics(IDirect3DDevice9 *device) {
    IDirect3DTexture9 *control = NULL;
    if (SUCCEEDED(IDirect3DDevice9_CreateTexture(device, 8, 8, 1, 0, D3DFMT_A8R8G8B8,
        D3DPOOL_MANAGED, &control, NULL)) && control) status[8] = OK;
#ifdef CHECK_WINHTTP
    for (unsigned i = 0; i < sizeof httpRefs / sizeof *httpRefs; ++i)
        if (!httpRefs[i]) ExitProcess(3);
    if (WinHttpCheckPlatform()) status[9] = OK;
#else
    HMODULE compiler = LoadLibraryA("d3dcompiler_43.dll");
    if (!compiler) status[9] = ABSENT;
    else if (GetProcAddress(compiler, "D3DCompile")) status[9] = OK;
#endif
    typedef HRESULT (WINAPI *Texture)(IDirect3DDevice9*, UINT, UINT, UINT, DWORD,
                                      D3DFORMAT, D3DPOOL, IDirect3DTexture9**);
    typedef HRESULT (WINAPI *Compile)(LPCSTR, UINT, void*, void*, LPCSTR, LPCSTR,
                                       DWORD, void**, void**, void**);
    HMODULE lib = LoadLibraryA("d3dx9_43.dll");
    if (!lib) {
        status[6] = status[7] = 0xff9750cc;
        return;
    }
    Texture create = (Texture)GetProcAddress(lib, "D3DXCreateTexture");
    if (!create) status[6] = ABSENT;
    IDirect3DTexture9 *texture = NULL;
    if (create && SUCCEEDED(create(device, 8, 8, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED,
                                    &texture)) && texture) status[6] = OK;
    Compile compile = (Compile)GetProcAddress(lib, "D3DXCompileShader");
    if (!compile) status[7] = ABSENT;
    const char shader[] = "float4 main():COLOR0{return float4(1,0,0,1);}";
    void *code = NULL;
    if (compile && SUCCEEDED(compile(shader, sizeof shader - 1, NULL, NULL, "main",
                                    "ps_3_0", 0, &code, NULL, NULL)) && code) status[7] = OK;
}

#ifdef CHECK_TEXTURES
#include "texture_checks.h"
#ifdef CHECK_FILTERS
#include "filter_checks.h"
#endif
#endif

#ifdef CHECK_STORAGE
#include "storage_checks.h"
#endif

#ifdef CHECK_INIT
#include "init48.h"
#endif
#ifdef CHECK_COMPAT
#include "compat47.h"
#endif

#ifdef INTEGRATED
#include "integration411.h"
#endif

void start(void) {
    static WNDCLASSA wc;
    static D3DPRESENT_PARAMETERS params;
    wc.lpfnWndProc = DefWindowProcA;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "ServicesProbe";
    if (!RegisterClassA(&wc)) ExitProcess(1);
    HWND window = CreateWindowExA(0, wc.lpszClassName, "Services", WS_POPUP | WS_VISIBLE,
        0, 0, 640, 480, NULL, NULL, wc.hInstance, NULL);
    IDirect3D9 *api = Direct3DCreate9(D3D_SDK_VERSION);
    params.hDeviceWindow = window;
    params.Windowed = TRUE;
    params.BackBufferWidth = 640;
    params.BackBufferHeight = 480;
    params.BackBufferCount = 1;
    params.SwapEffect = D3DSWAPEFFECT_DISCARD;
    IDirect3DDevice9 *device = NULL;
    if (!window || !api || FAILED(IDirect3D9_CreateDevice(api, 0, D3DDEVTYPE_HAL, window,
        D3DCREATE_HARDWARE_VERTEXPROCESSING, &params, &device))) ExitProcess(2);
    for (int i = 0; i < 10; ++i) status[i] = FAIL;
#ifdef INTEGRATED
    startIntegration(window,device);
#elif defined(CHECK_INIT)
    checkInit();
#elif defined(CHECK_COMPAT)
    checkCompat();
#elif defined(CHECK_STORAGE)
    checkStorage();
#elif defined(CHECK_FILTERS)
    checkBlocks(device);
#elif defined(CHECK_TEXTURES)
    textureChecks(device);
#else
    storage();
    typedef DWORD (__cdecl *Helper)(DWORD);
    HMODULE lib = LoadLibraryA("probehelper.dll");
    Helper helper = lib ? (Helper)GetProcAddress(lib, "ProbeValue") : NULL;
    if (helper && helper(19) == 64) status[3] = OK;
    initInput(window);
    HMODULE pad = LoadLibraryA("xinput1_3.dll");
    if (pad) readPad = (PadState)GetProcAddress(pad, MAKEINTRESOURCEA(2));
    if (playTone(window)) status[2] = OK;
    graphics(device);
#endif
#if defined(WAIT414) && WAIT414 == -1
    LARGE_INTEGER freq, start, end;
    if (!QueryPerformanceFrequency(&freq) || freq.QuadPart<=0) ExitProcess(46);
#endif
    for (;;) {
#if defined(WAIT414) && WAIT414 == -1
        if (!QueryPerformanceCounter(&start)) ExitProcess(46);
#endif
        MSG msg;
        while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
#ifdef INTEGRATED
            if (msg.message == WM_QUIT) finishIntegration();
#else
            if (msg.message == WM_QUIT) ExitProcess(0);
#endif
            TranslateMessage(&msg);
            DispatchMessageA(&msg);
        }
#ifdef INTEGRATED
        if (GetAsyncKeyState(VK_ESCAPE) & 0x8000) finishIntegration();
        pollInput();
        drawIntegration(device);
#else
        if (GetAsyncKeyState(VK_ESCAPE) & 0x8000) ExitProcess(0);
#if !defined(CHECK_TEXTURES) && !defined(CHECK_STORAGE) && !defined(CHECK_COMPAT) && !defined(CHECK_INIT)
        pollInput();
#endif
        IDirect3DDevice9_Clear(device, 0, NULL, D3DCLEAR_TARGET, 0xff101820, 1, 0);
        for (int i = 0; i < 10; ++i) {
            D3DRECT rect = {64*i+3, 3, 64*i+61, 477};
            IDirect3DDevice9_Clear(device, 1, &rect, D3DCLEAR_TARGET, status[i], 1, 0);
        }
        IDirect3DDevice9_Present(device, NULL, NULL, NULL, NULL);
#endif
#ifndef WAIT414
        Sleep(16);
#elif WAIT414 == -1
        // Target 60 Hz. Deduct work already done and yield even on overruns.
        if (!QueryPerformanceCounter(&end) || end.QuadPart<start.QuadPart) ExitProcess(46);
        LONGLONG ticks=freq.QuadPart/60-(end.QuadPart-start.QuadPart);
        DWORD ms=ticks>0 ? (DWORD)((ticks*1000+freq.QuadPart/2)/freq.QuadPart) : 0;
        Sleep(ms ? ms : 1);
#else
        Sleep(WAIT414);
#endif
    }
}
