import unittest
from probes.analyze611 import validate, totals


class ReplayTests(unittest.TestCase):
    def test_registration_is_not_execution(self):
        reset = dict(action="hybrid", registered=3,
                     initial=dict(alive=3,entries=0,enteredUnits=0))
        live = dict(alive=2,entries=900,enteredUnits=1)
        validate(reset,live,"hybrid")
        for changes in [dict(enteredUnits=0),dict(enteredUnits=3),dict(alive=4),dict(entries=0)]:
            with self.assertRaises(ValueError):
                validate(reset,{**live,**changes},"hybrid")
        with self.assertRaises(ValueError):
            validate(reset,live,"jit")

    def test_evicted_slots_do_not_count(self):
        empty = dict(alive=0,entries=0,enteredUnits=0,evicted=9)
        reset = dict(action="jit",initial=empty)
        validate(reset,empty,"jit")
        with self.assertRaises(ValueError):
            validate(reset,dict(empty,alive=1),"jit")

    def test_sum_time_before_division(self):
        def run(mode, ms):
            return dict(reset=dict(action=mode),
                        early=dict(frame=dict(ms=ms,intervals=5,instructions=100000000,maxMs=ms),
                                   jit=dict(submitted=4)))
        result = totals([run("jit",200),run("hybrid",300),run("jit",800)],"jit","early")
        self.assertEqual(result,dict(fps=10,mips=200,maxMs=800,submitted=8))
