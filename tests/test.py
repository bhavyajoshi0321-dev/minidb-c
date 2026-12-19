import os, unittest, tempfile, pathlib, subprocess, struct
BIN=pathlib.Path(__file__).resolve().parents[1]/('minidb.exe' if os.name=='nt' else 'minidb')
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.db=pathlib.Path(self.tmp.name)/'db'; self.run_db('init',code=0)
 def run_db(self,cmd,*args,code=0):
  r=subprocess.run([str(BIN),cmd,str(self.db),*args],capture_output=True); self.assertEqual(r.returncode,code,r.stderr); return r.stdout.replace(b'\r\n',b'\n')
 def test_reopen(self):
  for k,v in [('0',''),('4294967295','hello'),('12','world')]:
   self.run_db('put',k,v); self.assertEqual(self.run_db('get',k),v.encode()+b'\n'); self.assertEqual(self.run_db('scan',k),v.encode()+b'\n')
  self.run_db('get','99',code=3)
 def test_duplicate(self):
  self.run_db('put','1','first'); before=self.db.read_bytes(); self.run_db('put','1','second',code=1); self.assertEqual(before,self.db.read_bytes()); self.run_db('init',code=1)
 def test_duplicate_on_disk(self):
  self.run_db('put','1','first'); data=self.db.read_bytes(); self.db.write_bytes(data+data[8:]); self.run_db('get','1',code=1)
 def test_truncation(self):
  self.run_db('put','1','abc'); data=self.db.read_bytes()
  for n in list(range(8))+list(range(9,len(data))):
   self.db.write_bytes(data[:n]); self.run_db('get','1',code=1)
 def test_corruption(self):
  self.run_db('put','1','abc'); data=self.db.read_bytes()
  for i in range(len(data)):
   bad=bytearray(data); bad[i]^=1; self.db.write_bytes(bad); self.run_db('get','1',code=1)
 def test_format(self):
  self.run_db('put','16909060','x'); self.assertEqual(self.db.read_bytes()[:16],b'MINIDB01'+struct.pack('<II',16909060,1))
 def test_bounds(self):
  for k in ['-1','4294967296','1x',''] : self.run_db('get',k,code=2)
  self.run_db('put','1','x'*4097,code=1); self.run_db('put','1','x'*4096)
 def test_browser_fixture_bytes(self):
  fixture=[('1','alpha'),('42','ember'),('32769','coral'),('7','linen'),('65537','cedar'),('9001','umber')]
  for key,value in fixture: self.run_db('put',key,value)
  self.assertEqual(self.db.read_bytes()[76:93],bytes.fromhex('01 00 01 00 05 00 00 00 DB CB 57 DF 63 65 64 61 72'))
  self.assertEqual(self.run_db('get','65537'),b'cedar\n')
  self.assertEqual(self.run_db('scan','65537'),b'cedar\n')
 def test_collision(self):
  for k in ['1','32769','65537']: self.run_db('put',k,k)
  for k in ['1','32769','65537']: self.assertEqual(self.run_db('get',k),k.encode()+b'\n')
if __name__=='__main__': unittest.main(verbosity=2)
