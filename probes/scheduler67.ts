// Run with Bun against the local patched sibling runtime.
import assert from "node:assert/strict";
import { join } from "node:path";
const baseline = process.env.SCHEDULER_BASELINE;
if (baseline) {
    Bun.plugin({
        name: "scheduler-baseline",
        setup(builder) {
            builder.onLoad({filter: /[\\/]scheduler[\\/](scheduler|wait-engine)\.ts$/}, async ({path}) => ({
                contents: await Bun.file(join(baseline, path.split(/[\\/]/).pop()!)).text(),
                loader: "ts",
            }));
        },
    });
}
const {Scheduler} = await import("../../bottleship-v080/src/worker/core/scheduler/scheduler");
const {ThreadState, WaitReason} = await import("../../bottleship-v080/src/worker/core/scheduler/types");

const s: any = new Scheduler();
const cpu = {reg32:new Int32Array(8), instruction_pointer:new Int32Array([123]),
    flags:new Int32Array(1), sreg:new Int16Array(8),segment_offsets:new Int32Array(8),
    instruction_counter:new Int32Array([12])};
s.process={getCurrentMemory:()=>null};s.currentThreadId=1;
s.threads.set(1,{id:1,state:ThreadState.RUNNING,lastSwitchInsn:0});
s.runQueue.push(2);
s.pinDefersSwitch=()=>false;s.shouldDeferSwitchForCriticalRuntime=()=>true;
let queries=0;
const quantum=s.quantumExpired.bind(s);
s.quantumExpired=(...args:any[])=>{queries++;return quantum(...args)};
const tick=()=>{s.switchRequested=true;s.preemptAtTickBoundary(cpu)};
tick();
assert.equal(s.switchRequested,true);
s.switchRequested=false;
s.preemptAtTickBoundary(cpu);
assert.equal(s.lastTickExit,7);
assert.equal(queries,baseline?2:1);
const result:any={queries};
let aliasCalls=0, snapshots=0;
let aliases=[7];
s.syncObjects.setEvent=()=>true;
s.syncObjects.resetEvent=()=>true;
s.syncObjects.getEventAliases=()=>{aliasCalls++;return aliases};
const snapshot=s.waitEngine.getHandleWaiters.bind(s.waitEngine);
s.waitEngine.getHandleWaiters=(h:number)=>{snapshots++;return snapshot(h)};
const sets=s.waitEngine.handleWaiters;
const wake:number[]=[];
let auto=false;
s.syncObjects.checkWait=()=>({ready:true,result:0,consumeAutoReset:auto?[7]:[]});
s.syncObjects.consumeWait=()=>{};
s.wakeThread=(t:any)=>{wake.push(t.id);for(const set of sets.values())set.delete(t.id)};
for(const id of [2,3,4,5]) s.threads.set(id,{id,state:ThreadState.WAITING,suspendCount:id===2?1:0,
    waitInfo:{reason:WaitReason.SINGLE_OBJECT,handles:[7],waitAll:false}});
sets.set(7,new Set([2,3,4]));
assert.ok(s.hasWaitersForHandle(7));
s.setEvent(7);
assert.deepEqual(wake,[3,4]);
result.aliasCalls=aliasCalls;
result.snapshots=snapshots;
assert.equal(aliasCalls,baseline?3:2);
assert.equal(snapshots,baseline?3:1);
aliases=[7,8];
sets.set(7,new Set([2,3,4]));
sets.set(8,new Set([4,5]));
wake.length=0;
auto=true;
s.setEvent(7);
assert.deepEqual(wake,[3]);
auto=false;
s.pulseEvent(7);
assert.deepEqual(wake,[3,4,5]);
// A non-consuming wait must be tested once even with two aliases.
let checked=0;
s.syncObjects.checkWait=()=>{checked++;return {ready:false}};
sets.set(7,new Set([2,4]));
sets.set(8,new Set([4]));
s.setEvent(7);
assert.equal(checked,1);
aliases=[];
assert.equal(s.hasWaitersForHandle(7),true);
s.syncObjects.setEvent=()=>false;
assert.equal(s.setEvent(7),false);
assert.equal(checked,1);
s.syncObjects.setEvent=()=>true;
sets.clear();
aliases=[7];
assert.equal(s.hasWaitersForHandle(7),false);
function bench(fn:()=>void){
    const times=[];
    for(let j=0;j<8;j++){
        const t=performance.now();
        for(let i=0;i<100000;i++)fn();
        if(j)times.push(performance.now()-t);
    }
    return +times.sort((a,b)=>a-b)[3].toFixed(3);
}
result.emptySignalMs=bench(()=>s.setEvent(7));
s.runQueue.length=1;
result.tickMs=bench(tick);
console.log(JSON.stringify(result));
