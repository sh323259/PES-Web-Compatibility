// Injected into the development dispatcher only during --lookup-trace.
// Classify names in memory. No raw paths, registry values or handles leave the worker.
if (/GetAvailableVidMem|GetAvailableTextureMem|GetAdapterIdentifier|GetDeviceCaps|DirectDrawCreate|Direct3DCreate9|DirectDraw.*GetCaps|GetAdapterDisplayMode|EnumDisplayDevices|CreateDXGIFactory/i.test(thunkName)) {
    const readMiB = p => p && p+4 <= this.cachedMem8.length
        ? new DataView(this.cachedMem8.buffer, this.cachedMem8.byteOffset).getUint32(p,true) / 1048576 : null;
    const memory = thunkName === "ddraw:IDirectDraw7_GetAvailableVidMem" && (result?.value ?? result) === 0
        ? {totalMiB:readMiB(this.reusableArgs[2]>>>0),freeMiB:readMiB(this.reusableArgs[3]>>>0)} : undefined;
    console.debug("phase50 "+JSON.stringify({graphics:thunkName,seq:this.thunkCount,memory}));
}
if (query56) {
    query56.outputBytes = size56();
    globalThis.__phase56Until = this.thunkCount + 3;
} else if (this.thunkCount <= globalThis.__phase56Until) {
    console.debug("phase50 "+JSON.stringify({following:thunkName,seq:this.thunkCount}));
}
if (/^user32:MessageBox[AW]$/.test(thunkName)) {
    console.debug("phase50 "+JSON.stringify({dialogCall:thunkName,seq:this.thunkCount}));
} else if (/^(advapi32:Reg(OpenKey(Ex)?|QueryValueEx|GetValue)|kernel32:(CreateFile|FindFirstFile|GetFileAttributes(Ex)?|GetCurrentDirectory|GetModuleFileName|GetFullPathName|SetCurrentDirectory))[AW]$/.test(thunkName)) {
    const api = thunkName.split(":")[1];
    const reg = api.startsWith("Reg");
    const open = api.startsWith("RegOpen");
    const args54 = this.reusableArgs;
    const wide = api.endsWith("W");
    let p = /^(GetCurrentDirectory|GetModuleFileName)/.test(api) ? 0 : args54[reg ? 1 : 0] >>> 0;
    const m = this.cachedMem8;
    let key = "";
    for (let i = 0; p && i < 260 && p + Number(wide) < m.length; i++, p += wide ? 2 : 1) {
        const c = m[p] | (wide ? m[p+1] << 8 : 0);
        if (!c) break;
        key += String.fromCharCode(c);
    }
    key = key.toLowerCase().replaceAll("/", "\\");
    const target = reg
        ? (/^software\\(wow6432node\\)?konami\\pes2013\\?$/.test(key) ? "install-subkey"
            : ["installdir","version","installpath","path"].includes(key) ? key : "other")
        : !key ? "none" : /^[a-z]:\\/.test(key) ? "absolute" : key.startsWith("\\") ? "rooted" : "relative";
    const hive = open ? ({2147483650:"HKLM",2147483649:"HKCU"})[args54[0]>>>0] || "other" : undefined;
    const explicitWow = open ? key.includes("\\wow6432node\\") : undefined;
    const viewFlags = api.startsWith("RegOpenKeyEx") ? args54[3] & 0x300 : undefined;
    const guestRoot = api.startsWith("SetCurrentDirectory") ? key === "c:\\" : undefined;
    // Classify in the worker. Never return unknown names, payloads or guest handles.
    const category57 = !query56 ? undefined :
        target !== "other" ? "installation" :
        /^(language|lang|locale|region|country|codepage)$/.test(key) ? "locale" :
        /^(datadir|datapath|installlocation|savepath|gamepath|exepath)$/.test(key) ? "directory" :
        /serial|license|activation|registration|auth|productid|key|code|pid/.test(key) ? "restricted" : "unknown";
    if (query56) query56.matchesCodeField = key === "code";
    let guest57;
    if (open && hive === "HKLM" && target === "install-subkey") {
        const registry = System.getInstance().registry;
        const values = registry.mergedValues(registry.guestKey(hive, key));
        guest57 = {installdir: values?.get("installdir")?.type ?? null,
                   version: values?.get("version")?.type ?? null};
    }
    const seq = this.thunkCount;
    const report54 = (r, asyncCall = false) => {
        const code = (r?.value ?? r) >>> 0;
        const failed = reg ? code !== 0 : /^(CreateFile|FindFirstFile|GetFileAttributes[AW])/.test(api)
            ? code === 0xffffffff : !code;
        console.debug("phase50 "+JSON.stringify({lookup:api,seq,query56,category57,guest57,hive,target,explicitWow,viewFlags,guestRoot,failed,
            status:reg ? code : failed ? (asyncCall ? null : this.cachedScheduler?.getLastError()) : 0}));
    };
    if (result?.then) result.then(r => report54(r, true),()=>{});
    else report54(result);
}
