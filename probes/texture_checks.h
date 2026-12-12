/* SPDX-License-Identifier: MIT
 * Guest-side verification. Each success requires an object, data or an expected error.
 */
#include <d3dx9.h>

static DWORD pixel(IDirect3DSurface9 *surface, int x, int y) {
    D3DLOCKED_RECT lock;
    if (FAILED(IDirect3DSurface9_LockRect(surface, &lock, NULL, D3DLOCK_READONLY))) return 0;
    DWORD value = *(DWORD *)((BYTE *)lock.pBits + y * lock.Pitch + x * 4);
    IDirect3DSurface9_UnlockRect(surface);
    return value;
}

static void checkSurface(IDirect3DDevice9 *device) {
    IDirect3DTexture9 *tex = NULL;
    IDirect3DSurface9 *surface = NULL;
    D3DSURFACE_DESC desc;
    if (FAILED(D3DXCreateTexture(device, 8, 4, 0, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &tex))
        || !tex) return;
    if (SUCCEEDED(IDirect3DTexture9_GetLevelDesc(tex, 0, &desc)) &&
        desc.Width == 8 && desc.Height == 4 && desc.Format == D3DFMT_A8R8G8B8 &&
        IDirect3DTexture9_GetLevelCount(tex) == 4) status[0] = OK;
    if (FAILED(IDirect3DTexture9_GetSurfaceLevel(tex, 0, &surface)) || !surface) return;
    static DWORD bg[32];
    for (int i = 0; i < 32; i++) bg[i] = 0xff123456;
    RECT full = {0,0,8,4};
    if (SUCCEEDED(D3DXLoadSurfaceFromMemory(surface,NULL,NULL,bg,D3DFMT_A8R8G8B8,
        32,NULL,&full,D3DX_FILTER_NONE,0)) && pixel(surface,7,3)==0xff123456) status[1] = OK;
    static const DWORD padded[3][4] = {
        {0,0,0,0}, {0,0xff112233,0xff445566,0}, {0,0xff778899,0xffabcdef,0}
    };
    RECT src = {1,1,3,3}, dst = {3,1,5,3}, bad = {7,2,9,4};
    if (SUCCEEDED(D3DXLoadSurfaceFromMemory(surface,NULL,&dst,padded,D3DFMT_A8R8G8B8,
        16,NULL,&src,D3DX_FILTER_NONE,0xff445566))) {
        if (pixel(surface,3,1)==0xff112233 && pixel(surface,4,2)==0xffabcdef &&
            pixel(surface,5,2)==0xff123456) status[2] = OK;
        if ((pixel(surface,4,1) >> 24)==0 && pixel(surface,3,2)==0xff778899) status[3] = OK;
    }
    if (D3DXLoadSurfaceFromMemory(surface,NULL,&bad,padded,D3DFMT_A8R8G8B8,
        16,NULL,&src,1,0)==D3DERR_INVALIDCALL &&
        D3DXLoadSurfaceFromMemory(surface,NULL,&dst,padded,D3DFMT_A8R8G8B8,
        4,NULL,&src,1,0)==D3DERR_INVALIDCALL && pixel(surface,7,3)==0xff123456) status[4] = OK;
    IDirect3DSurface9_Release(surface);
    IDirect3DTexture9_Release(tex);
}

static void checkCube(IDirect3DDevice9 *device) {
    IDirect3DCubeTexture9 *cube = NULL;
    IDirect3DSurface9 *face = NULL;
    if (FAILED(D3DXCreateCubeTexture(device,2,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&cube))
        || !cube) return;
    if (SUCCEEDED(IDirect3DCubeTexture9_GetCubeMapSurface(cube,D3DCUBEMAP_FACE_NEGATIVE_Z,
        0,&face)) && face) {
        status[5] = OK;
        static const WORD colors[] = {0xf800,0x07e0,0x001f,0xffff};
        RECT src = {0,0,2,2};
        if (SUCCEEDED(D3DXLoadSurfaceFromMemory(face,NULL,NULL,colors,D3DFMT_R5G6B5,
            4,NULL,&src,1,0)) && pixel(face,0,0)==0xffff0000 && pixel(face,1,0)==0xff00ff00 &&
            pixel(face,0,1)==0xff0000ff && pixel(face,1,1)==0xffffffff) status[6] = OK;
        IDirect3DSurface9_Release(face);
    }
    IDirect3DCubeTexture9_Release(cube);
}

static void checkVolume(IDirect3DDevice9 *device) {
    IDirect3DVolumeTexture9 *tex = NULL;
    IDirect3DVolume9 *vol = NULL;
    D3DVOLUME_DESC desc;
    if (FAILED(D3DXCreateVolumeTexture(device,4,4,4,1,0,D3DFMT_A8R8G8B8,
        D3DPOOL_MANAGED,&tex)) || !tex) return;
    if (FAILED(IDirect3DVolumeTexture9_GetVolumeLevel(tex,0,&vol)) || !vol) return;
    if (SUCCEEDED(IDirect3DVolume9_GetDesc(vol,&desc)) && desc.Width==4 &&
        desc.Height==4 && desc.Depth==4) status[7] = OK;
    static DWORD voxels[24];
    voxels[0] = 0xffdd0033;
    voxels[17] = 0xff22cc55;
    D3DBOX dst = {1,1,3,3,1,3}, src = {0,0,2,2,0,2};
    D3DLOCKED_BOX lock;
    if (SUCCEEDED(D3DXLoadVolumeFromMemory(vol,NULL,&dst,voxels,D3DFMT_A8R8G8B8,
        16,48,NULL,&src,1,0)) &&
        SUCCEEDED(IDirect3DVolume9_LockBox(vol,&lock,NULL,D3DLOCK_READONLY))) {
        BYTE *base = lock.pBits;
        if (*(DWORD *)(base+lock.SlicePitch+lock.RowPitch+4)==voxels[0] &&
            *(DWORD *)(base+2*lock.SlicePitch+2*lock.RowPitch+8)==voxels[17]) status[8] = OK;
        IDirect3DVolume9_UnlockBox(vol);
    }
    if (D3DXLoadVolumeFromMemory(vol,NULL,&dst,voxels,D3DFMT_A8R8G8B8,
        16,12,NULL,&src,1,0)==D3DERR_INVALIDCALL) status[9] = OK;
    IDirect3DVolume9_Release(vol);
    IDirect3DVolumeTexture9_Release(tex);
}

static void textureChecks(IDirect3DDevice9 *device) {
    checkSurface(device);
    checkCube(device);
    checkVolume(device);
}
