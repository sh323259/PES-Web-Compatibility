/* SPDX-License-Identifier: MIT. Local-only offline contract, no real server. */
static void checkCompat(void) {
    typedef DWORD (__cdecl *Proc)(DWORD);
    HMODULE a=LoadLibraryA("probehelper.dll"), b=LoadLibraryW(L"probehelper.dll");
    Proc f=a?(Proc)GetProcAddress(a,"ProbeValue"):NULL;
    if(a && b==a && f && f(19)==64 && !GetProcAddress(a,"MissingProbeValue")
       && FreeLibrary(b) && f(1)==10) status[0]=OK;
    if(a) FreeLibrary(a);
    HMODULE h=LoadLibraryW(L"winhttp.dll");
    typedef BOOL (WINAPI *Check)(void);
    Check chk=h?(Check)GetProcAddress(h,"WinHttpCheckPlatform"):NULL;
    if(chk && chk() && WinHttpCheckPlatform()) status[1]=OK;
    HINTERNET s=WinHttpOpen(L"LocalProbe",WINHTTP_ACCESS_TYPE_NO_PROXY,NULL,NULL,0);
    HINTERNET c=WinHttpConnect(s,L"offline.invalid",80,0);
    HINTERNET r=WinHttpOpenRequest(c,L"GET",L"/",NULL,NULL,NULL,0);
    if(s && c && r && s!=c && c!=r && r!=s) status[2]=OK;
    if(!WinHttpOpenRequest(s,NULL,NULL,NULL,NULL,NULL,0) && GetLastError()==ERROR_WINHTTP_INCORRECT_HANDLE_TYPE
       && WinHttpSetStatusCallback(s,NULL,0,0)==NULL) status[3]=OK;
    if(!WinHttpSendRequest(r,NULL,0,NULL,0,0,0) && GetLastError()==ERROR_WINHTTP_CANNOT_CONNECT
       && !WinHttpReceiveResponse(r,NULL) && GetLastError()==ERROR_WINHTTP_INCORRECT_HANDLE_STATE) status[4]=OK;
    DWORD n=4; BYTE buf[4]={1,2,3,4};
    if(!WinHttpQueryHeaders(r,WINHTTP_QUERY_STATUS_CODE,NULL,buf,&n,NULL)
       && GetLastError()==ERROR_WINHTTP_INCORRECT_HANDLE_STATE
       && !WinHttpQueryDataAvailable(r,&n) && GetLastError()==ERROR_WINHTTP_INCORRECT_HANDLE_STATE
       && !WinHttpReadData(r,buf,4,&n) && GetLastError()==ERROR_WINHTTP_INCORRECT_HANDLE_STATE
       && buf[0]==1 && buf[3]==4) status[5]=OK;
    if(WinHttpCloseHandle(r) && !WinHttpCloseHandle(r) && GetLastError()==ERROR_INVALID_HANDLE
       && WinHttpCloseHandle(c) && WinHttpCloseHandle(s)) {
        s=WinHttpOpen(NULL,WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,NULL,NULL,0);
        c=WinHttpConnect(s,L"offline.invalid",443,0);
        r=WinHttpOpenRequest(c,NULL,NULL,NULL,NULL,NULL,WINHTTP_FLAG_SECURE);
        if(r && WinHttpCloseHandle(s) && !WinHttpCloseHandle(c) && !WinHttpCloseHandle(r)
           && !WinHttpOpen(NULL,WINHTTP_ACCESS_TYPE_NO_PROXY,NULL,NULL,WINHTTP_FLAG_ASYNC)
           && GetLastError()==ERROR_NOT_SUPPORTED) status[6]=OK;
    }
    if(h) FreeLibrary(h);
    WCHAR roots[10]; roots[0]=roots[9]=0x7777;
    if(GetLogicalDriveStringsW(0,NULL)==9 && GetLogicalDriveStringsW(8,roots)==9 && roots[0]==0x7777) status[7]=OK;
    const WCHAR expected[]=L"C:\\\0D:\\\0";
    if(GetLogicalDriveStringsW(9,roots)==8 && roots[9]==0x7777 && GetLogicalDrives()==12){
        int i=0; while(i<9 && roots[i]==expected[i]) i++;
        if(i==9) status[8]=OK;
    }
    MMTIME m; m.wType=0;
    DWORD start=timeGetTime();
    if(timeGetSystemTime(&m,sizeof m)==TIMERR_NOERROR && m.wType==TIME_MS &&
       m.u.ms-start<=timeGetTime()-start && timeGetSystemTime(&m,1)!=TIMERR_NOERROR) status[9]=OK;
}
