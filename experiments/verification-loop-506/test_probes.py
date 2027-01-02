import unittest
if __package__:
    from . import probes as p
else:
    import probes as p


class ProbeTests(unittest.TestCase):
    def test_mutations(self):
        self.assertEqual(p.mutations({'a':True,'b':False},{'a':False,'b':True})['lost'],['a'])
        self.assertEqual(p.mutations({'a':True},{})['status'],'unknown')
        self.assertEqual(p.mutations({'a':True},{'a':1})['status'],'unknown')

    def test_speed(self):
        self.assertEqual(p.speed(20,10,{'a':'PASS'},{'a':'PASS'})['ratio'],2)
        for t in (0,True,float('nan'),float('inf')):
            self.assertEqual(p.speed(20,t,{'a':'PASS'},{'a':'PASS'})['status'],'unknown')
        self.assertEqual(p.speed(20,10,{'a':'PASS'},{'a':'SKIP'})['status'],'different')

    def test_qa(self):
        for reviewer in ('alice',' ','unavailable'):
            self.assertEqual(p.qa('alice',reviewer,'PASS','trace')['status'],'unknown')
        self.assertEqual(p.qa('alice','bob','PASS',None)['status'],'unknown')
        self.assertEqual(p.qa('alice','bob','FAIL','trace')['status'],'observed')

    def test_trace(self):
        rows=[('init','open','ready'),('ready','stop','done')]
        self.assertEqual(p.transitions(rows,rows)['status'],'same')
        self.assertEqual(p.transitions(rows,rows[:1])['status'],'unknown')
        self.assertEqual(p.transitions(rows,rows+[rows[1]])['status'],'unknown')
        self.assertEqual(p.transitions(rows,[rows[0],('ready','stop','error')])['index'],1)
        self.assertEqual(p.transitions(rows,[('init','open','x'),('x','close','done')])['status'],'unknown')
