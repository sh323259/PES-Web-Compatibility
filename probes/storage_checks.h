/* SPDX-License-Identifier: MIT
 * Read-only synthetic ROM plus a writable per-application overlay. */
static BOOL matchAt(const char *name, DWORD offset, DWORD expected, DWORD length) {
    HANDLE f=CreateFileA(name,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
    if (f==INVALID_HANDLE_VALUE) return FALSE;
    DWORD value=0, n=0;
    BOOL ok=SetFilePointer(f,offset,NULL,FILE_BEGIN)==offset &&
        ReadFile(f,&value,4,&n,NULL) && n==length && value==expected;
    CloseHandle(f);
    return ok;
}
static void checkStorage(void) {
    const char *last="bank40.bin";
    HANDLE f=CreateFileA(last,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
    if (f==INVALID_HANDLE_VALUE) return;
    DWORD size=GetFileSize(f,NULL);
    CloseHandle(f);
    if (size!=0x40000000 && size!=0x100000) return;
    if (matchAt("BANK00.BIN",0,0x41420000,4)) status[0]=OK;
    if (matchAt(last,524286,0x78563412,4)) status[1]=OK;
    if (matchAt(last,size-4,0x51520028,4)) status[2]=OK;
    if (matchAt(last,size-2,0x5152,2) && matchAt(last,size,0,0)) status[3]=OK;
    if (matchAt("tiles\\000\\00000.dat",0,0x60000000,4) &&
        matchAt("tiles\\099\\99573.dat",0,0x60000000+99573,4)) status[4]=OK;
    if (matchAt(last,101,0,4) && matchAt("bank19.bin",size-4,0x51520013,4) &&
        matchAt(last,0,0x41420000,4)) status[5]=OK;
    if (GetFileAttributesA("absent.bin")==INVALID_FILE_ATTRIBUTES) status[6]=OK;
    const char *name="state.dat";
    if (matchAt(name,0,0x11223344,4)) status[7]=OK;
    else if (matchAt(name,0,0xabcdef01,4)) status[7]=ACTIVE;
    f=CreateFileA(name,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,0,NULL);
    if (f==INVALID_HANDLE_VALUE) return;
    DWORD n=0, value=0xabcdef01;
    BOOL wrote=WriteFile(f,&value,4,&n,NULL);
    CloseHandle(f);
    if (wrote && n==4 && matchAt(name,0,value,4)) status[8]=OK;
    if (matchAt(name,4,0,0)) status[9]=OK;
}
