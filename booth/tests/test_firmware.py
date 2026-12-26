from pathlib import Path
import shutil,subprocess,tempfile,unittest
class FirmwareTests(unittest.TestCase):
 def test_host_state_machine(self):
  if not shutil.which('g++'):self.skipTest('g++ not installed; target compile still required')
  here=Path(__file__).resolve().parent
  with tempfile.TemporaryDirectory() as td:
   for core in ('2','3'):
    out=Path(td)/('firmware'+core)
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Wno-unused-parameter','-DESP_ARDUINO_VERSION_MAJOR='+core,'-I'+str(here/'arduino_stub'),str(here/'firmware_host.cpp'),'-o',str(out)],check=True)
    subprocess.run([str(out)],check=True)
