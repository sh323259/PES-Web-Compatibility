import {test, expect} from "bun:test";
import {D3D9RenderClient} from "../../bottleship-v080/src/worker/render/d3d9-render-client";
import {ThunkDispatcher} from "../../bottleship-v080/src/worker/core/thunking/thunk-dispatcher";

function fixture() {
    const messages:any[]=[];
    const client:any=Object.assign(Object.create(D3D9RenderClient.prototype), {
        batch:0, returnedBuffers:[], seededSize:0, smallRun:0, sentHandlerGeneration:1, sentMethodCount:0,
        handlers:{getWbufHandlerGeneration:()=>1},syncPresentTarget(){},
        exchangeStats:{seeds:0,batches:0,bytes:0,shrinks:0,peakCapacity:0},
        counters:{batches:0,bytes:0,recycledBatches:0,retiredBatch:0,maxInFlight:0},
        worker:{postMessage(payload:any, transfer:ArrayBuffer[]){
            messages.push(structuredClone(payload,{transfer}));
        }},
        presents:{retire(){}},retireWaiters:[]
    });
    const d:any=Object.assign(Object.create(ThunkDispatcher.prototype),{
        wbufQueueEnd:0,wbufDeferStats:{executes:0},isDataViewValid:()=>true,
        wbufSplitting:()=>true, wbufSplitClient:{
            ship:(q:Uint8Array,n:number)=>client.ship(q,n,5,["draw"])??true
        }
    });
    function send(n:number,value:number) {
        d.ensureWbufQueue(n);
        const old=d.wbufQueueU8;
        old.fill(value,0,n);
        d.wbufQueueEnd=n;
        d.executeWbufQueue();
        expect(d.wbufQueueEnd).toBe(0);
        expect(d.wbufQueueU32.buffer).toBe(d.wbufQueueU8.buffer);
        expect(d.wbufQueueU32.length).toBeGreaterThan(0);
        return old.byteLength===0;
    }
    function retire(n:number,value:number) {
        const msg=messages.shift();
        expect(msg.end).toBe(n);
        expect(new Uint8Array(msg.bytes,0,n).every(b=>b===value)).toBe(true);
        client.onMessage(structuredClone({type:"retired",batch:msg.batch,bytes:msg.bytes},{transfer:[msg.bytes]}));
    }
    return {client,send,retire};
}

test("transfer ownership only when a replacement is available",()=>{
    const {client,send,retire}=fixture();
    const g=globalThis as any;
    try {
        expect(send(70000,1)).toBe(false);
        retire(70000,1);
        g.__exchange610=true;
        expect(send(70000,2)).toBe(true);
        expect(send(70000,3)).toBe(false);
        retire(70000,2);
        retire(70000,3);
        expect(send(65536,4)).toBe(true);
        retire(65536,4);
        expect(send(65532,5)).toBe(false);
        retire(65532,5);
        expect(send(1100000,6)).toBe(true);
        retire(1100000,6);
        g.__d3d9SplitNoQueueRecycle=true;
        expect(send(1100000,7)).toBe(false);
        retire(1100000,7);
        expect(client.exchangeStats).toEqual({seeds:2,batches:3,bytes:1235536,shrinks:0,peakCapacity:2097152});
        expect(client.counters.retiredBatch).toBe(7);
    } finally {delete g.__exchange610;delete g.__d3d9SplitNoQueueRecycle}
});

test("subviews, shared memory and oversized allocations stay with the producer",()=>{
    const {client}=fixture();
    const g=globalThis as any;
    g.__exchange610=true;
    try {
        for (const q of [new Uint8Array(65537).subarray(1),new Uint8Array(new SharedArrayBuffer(65536)),
                         new Uint8Array(9<<20)]) expect(client.exchange(q,65536)).toBeUndefined();
    } finally {delete g.__exchange610}
});

test("oversized upload can recover only after eight consecutive small copies",()=>{
    const {client,send,retire}=fixture();
    const g=globalThis as any;
    g.__exchange610=true;
    try {
        const large=9<<20;
        expect(send(large,12)).toBe(false);
        retire(large,12);
        for(let i=0;i<7;i++){send(80000,i);retire(80000,i)}
        send(2<<20,20);retire(2<<20,20);
        for(let i=0;i<8;i++){
            expect(client.exchangeStats.shrinks).toBe(0);
            expect(send(80000,i)).toBe(false);
            retire(80000,i);
        }
        expect(client.exchangeStats.shrinks).toBe(1);
        expect(send(80000,42)).toBe(true);
        retire(80000,42);
    } finally {delete g.__exchange610}
});
