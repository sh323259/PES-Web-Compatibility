import unittest
from probes.report_endurance415 import intervals, segment, validate, PLAN


class EnduranceTests(unittest.TestCase):
    def test_nearest_rank_and_strict_limits(self):
        r=intervals([0,10000,30000,80000,180000,281000],0,1)
        self.assertEqual((r["n"],r["p50"],r["p99"],r["over50"],r["over100"]),(5,50,101,2,1))
        self.assertEqual(r["worstAtSec"],.281)

    def test_boundary_is_counted_once(self):
        times=[0,800000,1000000,1700000,2100000]
        a,b=(intervals(times,i,i+1) for i in range(2))
        self.assertEqual((a["n"],b["n"]),(1,2))
        self.assertEqual(b["maximum"],700)

    def test_bad_clock(self):
        with self.assertRaises(ValueError):
            intervals([0,100,99,1000],0,1)

    def test_cpu_and_replacement(self):
        samples=[dict(boot=0,t=t*1000,frames=t*50,rendererIds=[1],rendererCPU=t*.5,
                      privateMiB=2400+t) for t in (0,15,30)]
        row=segment(samples,{},0,30)
        self.assertEqual((row["cpuMs"],row["cpuPerSec"],row["medianMiB"]),(10,.5,2415))
        samples[1]["rendererIds"]=[2]
        self.assertIsNone(segment(samples,{},0,30)["cpuMs"])

    def test_corrupt_restore_and_truncated_trace(self):
        samples=[dict(boot=boot,gen=gen,pressed=pressed,hz=441,peak=-40,gridHash=t,t=t,
                      frames=t//20,privateMiB=2300) for boot,gen,pressed,t in
                 [(0,1,True,0),(0,1,False,100),(0,1,False,15100),(0,1,False,30100),
                  (1,1,False,30500),(1,2,True,31000)]]
        r=dict(seconds=30,bundle="paced414-7",mode="trace",flags=True,mask=7,rate=50,
               events=[dict(boot=i,type="process_exit",code=0,crashed=False) for i in (0,1)],
               continuous=True,restored=1,jitChecks=[1]*4,samples=samples,counts=[1501,1501])
        r["pass"]=True
        times=dict.fromkeys(("present","raf"),list(range(0,30000001,20000)))
        self.assertEqual(validate(r,PLAN[1],times)["whole"]["rate"],50)
        with self.assertRaisesRegex(ValueError,"counts"):
            validate(r,PLAN[1],dict(times,raf=[0]))
        samples[-2]["gen"]=0
        with self.assertRaisesRegex(ValueError,"restore"):
            validate(r,PLAN[1],times)
