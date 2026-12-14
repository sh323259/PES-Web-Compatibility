(() => {
 const connect = AudioNode.prototype.connect;
 const sources = new WeakMap();
 const meters = new Set();
 AudioNode.prototype.connect = function(dest,...args) {
   const result = connect.call(this,dest,...args);
   if(dest === this.context.destination && !sources.has(this)) {
     const a=this.context.createAnalyser();
     connect.call(this,a);
     sources.set(this,a);
     meters.add(new WeakRef(a));
   }
   return result;
 };
 const b = new Float32Array(2048);
 window.audio513={checks:0,active:0,peak:0};
 setInterval(()=>{
   let peak=0;
   for(const ref of meters){
     const a=ref.deref();
     if(!a){meters.delete(ref);continue;}
     if(a.context.state!=="running")continue;
     a.getFloatTimeDomainData(b);
     for(const v of b)peak=Math.max(peak,Math.abs(v));
   }
   const r=window.audio513;
   r.checks++;if(peak>0.0001)r.active++;
   r.peak=Math.max(r.peak,peak);
 },200);
})();
