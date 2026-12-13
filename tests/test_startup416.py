import unittest
from probes.report_startup416 import inspect


def sample():
    rows=[dict(gen=i,pressed=True,peak=-45,hz=441) for i in [1,2]]
    rows += [dict(t=i*1000,privateMiB=2500,pressed=False,peak=-40,hz=441) for i in range(14)]
    r=dict(seconds=14,mask=7,mode="detail",bundle="start416-7",reuse=True,restored=1,
           jitChecks=[1]*4,samples=rows,
           events=[dict(type="process_exit",boot=i,code=0,crashed=False) for i in range(2)])
    r["pass"]=True
    t=dict(present=[1000000+20000*i+50000*(i>=100) for i in range(701)])
    events=dict(io=dict(source="SyncAccessHandleSource",reads=2500,reused=2500),
                log=[["MajorGC",1999000,4000],["MinorGC",2050000,1000]])
    return r,t,events,(14,7,"detail",True)


class StartupChecks(unittest.TestCase):
    def test_relative_clock(self):
        data=inspect(*sample())
        self.assertEqual(data["early"]["maximum"],70)
        self.assertEqual(data["overlap"],["MajorGC"])

    def test_fallback_not_credited(self):
        args=sample()
        args[2]["io"]["reused"]=2499
        with self.assertRaisesRegex(ValueError,"OPFS"):
            inspect(*args)

    def test_stopped_trace(self):
        args=sample()
        args[1]["present"]=args[1]["present"][:10]
        with self.assertRaisesRegex(ValueError,"timing"):
            inspect(*args)

    def test_trace_drain_does_not_change_maximum(self):
        args=sample()
        args[1]["present"].append(26000000)
        self.assertEqual(inspect(*args)["whole"]["maximum"],70)

    def test_late_window_excludes_save(self):
        r,t,events,_=sample()
        r.update(seconds=65,mode="plain",restored=2)
        r["samples"].extend(dict(t=i*1000,privateMiB=2450,pressed=False,peak=-41,hz=441)
                            for i in range(14,65))
        r["samples"].append(dict(gen=3,pressed=True,peak=-40,hz=441))
        t["present"]=[i*20000+60000*(i>=3100) for i in range(3251)]
        data=inspect(r,t,{},(65,7,"plain",True))
        self.assertEqual(data["late"]["maximum"],20)
        self.assertEqual(data["whole"]["maximum"],80)
        self.assertIsNone(data["majorGC"])
