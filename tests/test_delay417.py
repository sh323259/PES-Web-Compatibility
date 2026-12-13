import unittest
from probes.report_delay417 import breakdown,measure,validate


class DelayTests(unittest.TestCase):
    def test_worker_markers(self):
        events=[["enter",1000],["backlog",1100],["permit",71000],["submit",71015],
                ["sleep",71100,1],["read",72000],["copied",72400,True],["enter",81000]]
        streams=[dict(kind="guest",events=events),dict(kind="page",events=[["raf",2000],["raf",81000]])]
        row=breakdown(streams,dict(worstAtSec=.081,maximum=80))
        self.assertEqual(row["backlog"],.1)
        self.assertEqual(row["permit"],69.9)
        self.assertEqual(row["readMs"],.4)
        self.assertEqual((row["hostCallbacks"],row["reused"]),(1,1))

    def test_misaligned_clock(self):
        with self.assertRaisesRegex(ValueError,"clock"):
            breakdown([dict(kind="guest",events=[["enter",9000]])],dict(worstAtSec=.081,maximum=80))

    def test_no_periodic_save(self):
        r=dict(seconds=90,mask=7,delay417=0,detailed=False,policy417="base",reuse=True,
               restored=1,jitChecks=[1]*4,events=[dict(type="process_exit",boot=i,code=0,crashed=False) for i in (0,1)],
               samples=[dict(boot=b,gen=g,pressed=pressed,peak=-45,hz=441) for b,g,pressed in
                        [(0,1,True),(1,1,False),(1,2,True)]])
        r["pass"]=True
        validate(r,(90,7,0,False,"base",True))
        r["delay417"]=37
        with self.assertRaisesRegex(ValueError,"Save"):
            validate(r,(90,7,37,False,"base",True))

    def test_whole_includes_last_partial_window(self):
        times=[i*20000+100000*(i>=3200) for i in range(3251)]
        rows=[dict(t=i*1000,boot=0,frames=i*50,privateMiB=2400) for i in range(1,66)]
        r=dict(samples=rows,rate=50,seconds=65,mask=7,delay417=60,policy417="limit",reuse=True,restored=2)
        result=measure(r,dict(present=times,raf=times))
        self.assertEqual(result["whole"]["maximum"],120)
        self.assertEqual([w["over50"] for w in result["windows"]],[0,0,1])
