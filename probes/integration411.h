/* SPDX-License-Identifier: MIT. One work item per frame; shared state is
 * exchanged only across the request and completion events. */
#include "thread4101.c"
#include "sm3_triangle.h"

static HANDLE request, complete, worker;
static DWORD workerId, frame;
static volatile DWORD command, completed;
static volatile BOOL saved, prior;

static DWORD WINAPI serviceWorker(void *unused) {
    record(4);
    prior = readMarker();
    for (;;) {
        if (WaitForSingleObject(request,5000)!=WAIT_OBJECT_0) return 91;
        if (command==2) return 73;
        if (command==1 && !saved) {
            storage();
            saved = status[4]==OK;
        }
        if (saved && !readMarker()) return 92;
        completed++;
        if (!SetEvent(complete)) return 93;
    }
}

static void startIntegration(HWND w, IDirect3DDevice9 *d) {
    if (trace!=8) ExitProcess(10);
    trace=0;
    initInput(w);
    HMODULE pad=LoadLibraryA("xinput1_3.dll");
    if (pad) readPad=(PadState)GetProcAddress(pad,MAKEINTRESOURCEA(2));
    if (!keyboard || !readPad || !playTone(w)) ExitProcess(11);
    IDirect3DVertexShader9 *v=NULL;
    IDirect3DPixelShader9 *p=NULL;
    IDirect3DVertexDeclaration9 *decl=NULL;
    if (FAILED(IDirect3DDevice9_CreateVertexDeclaration(d,layout,&decl)) ||
        FAILED(IDirect3DDevice9_SetVertexDeclaration(d,decl)) ||
        FAILED(IDirect3DDevice9_CreateVertexShader(d,vs,&v)) ||
        FAILED(IDirect3DDevice9_SetVertexShader(d,v)) ||
        FAILED(IDirect3DDevice9_CreatePixelShader(d,ps,&p)) ||
        FAILED(IDirect3DDevice9_SetPixelShader(d,p)) ||
        FAILED(IDirect3DDevice9_SetRenderState(d,D3DRS_ZENABLE,FALSE)) ||
        FAILED(IDirect3DDevice9_SetRenderState(d,D3DRS_CULLMODE,D3DCULL_NONE))) ExitProcess(12);
    request=CreateEventW(NULL,FALSE,FALSE,NULL);
    complete=CreateEventW(NULL,FALSE,FALSE,NULL);
    if (!request || !complete) ExitProcess(13);
    worker=CreateThread(NULL,0,serviceWorker,NULL,0,&workerId);
    if (!worker) ExitProcess(14);
}

static void drawIntegration(IDirect3DDevice9 *d) {
    command=(status[0]==ACTIVE && status[1]==ACTIVE);
    if (!SetEvent(request) || WaitForSingleObject(complete,3000)!=WAIT_OBJECT_0) ExitProcess(20);
    if (completed!=++frame || owner!=workerId || trace!=1234) ExitProcess(21);
    status[2]=saved?OK:ABSENT;
    status[3]=prior?OK:ABSENT;
    if (FAILED(IDirect3DDevice9_Clear(d,0,NULL,D3DCLEAR_TARGET,0xff101820,1,0))) ExitProcess(22);
    for (int i=0;i<4;i++) {
        D3DRECT rect={i*160+4,4,i*160+156,36};
        IDirect3DDevice9_Clear(d,1,&rect,D3DCLEAR_TARGET,status[i],1,0);
    }
    for (int i=0;i<16;i++) {
        D3DRECT rect={i*40+2,448,i*40+38,476};
        IDirect3DDevice9_Clear(d,1,&rect,D3DCLEAR_TARGET,(frame>>i)&1?OK:ABSENT,1,0);
    }
    if (FAILED(IDirect3DDevice9_BeginScene(d)) ||
        FAILED(IDirect3DDevice9_SetPixelShaderConstantF(d,0,
            (status[0]==ACTIVE || status[1]==ACTIVE)?orange:blue,1)) ||
        FAILED(IDirect3DDevice9_DrawPrimitiveUP(d,D3DPT_TRIANGLELIST,1,vertices,sizeof vertices[0])) ||
        FAILED(IDirect3DDevice9_EndScene(d)) ||
        FAILED(IDirect3DDevice9_Present(d,NULL,NULL,NULL,NULL))) ExitProcess(23);
}

static void finishIntegration(void) {
    DWORD code=0;
    command=2;
    if (!SetEvent(request) || WaitForSingleObject(worker,4000)!=WAIT_OBJECT_0) ExitProcess(30);
    if (!GetExitCodeThread(worker,&code) || code!=73 || trace!=1234567) ExitProcess(31);
    CloseHandle(worker);
    CloseHandle(request);
    CloseHandle(complete);
    ExitProcess(saved && frame>=8 ? 0 : 32);
}
