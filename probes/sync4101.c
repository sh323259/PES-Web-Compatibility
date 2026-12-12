/* SPDX-License-Identifier: MIT. Exit bits 1/2/4/8 = event/mutex/semaphore/handoff. */
#include <windows.h>
static HANDLE ready, go, lock;
static DWORD WINAPI run(void *param) {
    if (WaitForSingleObject(lock,25)!=WAIT_TIMEOUT) return 1;
    if (!SetEvent(ready) || WaitForSingleObject(go,3000)!=WAIT_OBJECT_0) return 2;
    if (WaitForSingleObject(lock,1000)!=WAIT_OBJECT_0 || !ReleaseMutex(lock)) return 3;
    return 73;
}
void start(void) {
    DWORD bits=0, code=0;
    HANDLE e=CreateEventW(NULL,FALSE,FALSE,NULL);
    if (e && WaitForSingleObject(e,0)==WAIT_TIMEOUT && SetEvent(e) &&
        WaitForSingleObject(e,0)==WAIT_OBJECT_0 && WaitForSingleObject(e,0)==WAIT_TIMEOUT) bits|=1;
    lock=CreateMutexW(NULL,TRUE,NULL);
    if (lock && WaitForSingleObject(lock,0)==WAIT_OBJECT_0 && ReleaseMutex(lock)) bits|=2;
    HANDLE sem=CreateSemaphoreW(NULL,0,2,NULL);
    LONG prev=-1;
    if (sem && ReleaseSemaphore(sem,2,&prev) && prev==0 &&
        !ReleaseSemaphore(sem,1,NULL) && WaitForSingleObject(sem,0)==0 &&
        WaitForSingleObject(sem,0)==0 && WaitForSingleObject(sem,0)==WAIT_TIMEOUT) bits|=4;
    ready=CreateEventW(NULL,TRUE,FALSE,NULL);
    go=CreateEventW(NULL,FALSE,FALSE,NULL);
    HANDLE h=CreateThread(NULL,0,run,NULL,0,NULL);
    if (h && WaitForSingleObject(ready,3000)==0 && WaitForSingleObject(ready,0)==0 &&
        ResetEvent(ready) && WaitForSingleObject(ready,0)==WAIT_TIMEOUT &&
        ReleaseMutex(lock) && SetEvent(go) && WaitForSingleObject(h,4000)==0 &&
        GetExitCodeThread(h,&code) && code==73) bits|=8;
    ExitProcess(bits);
}
