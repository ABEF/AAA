"""Keep the isolated measurement group alive until its charged peak is captured."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path

def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def write(path,body):
 with path.open('xb')as handle:handle.write(body);handle.flush();os.fsync(handle.fileno())

def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('normal','secondary'),required=True)
 p.add_argument('--producer-sha256',required=True);p.add_argument('arguments',nargs=argparse.REMAINDER);a=p.parse_args()
 assert os.geteuid()==65534 and a.arguments and a.arguments[0]=='--'
 name={'normal':'concurrency_worker_r11.py','secondary':'concurrency_secondary_r11.py'}[a.mode]
 source=Path('/inputs')/name
 assert hashlib.sha256(source.read_bytes()).hexdigest()==a.producer_sha256
 child=subprocess.Popen([sys.executable,'-B',str(source),*a.arguments[1:]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 code=child.wait()
 value={'schema':1,'mode':a.mode,'producer_sha256':a.producer_sha256,'producer_PID':child.pid,
        'wrapper_PID':os.getpid(),'actual_producer_returncode':code,'producer_wait_completed':True}
 body=encoded(value);base=Path('/work')/('CONTROL_'+a.mode.upper())
 write(base.with_suffix('.json'),body)
 release=Path(str(base)+'_RELEASE.json');until=time.monotonic()+10
 while not release.exists():
  if time.monotonic()>=until:return 125
  time.sleep(.025)
 assert release.stat().st_size<=65536
 assert json.loads(release.read_bytes())=={'completion_sha256':hashlib.sha256(body).hexdigest(),'charged_memory_captured':True}
 return code if code>=0 else 128-code

if __name__=='__main__':raise SystemExit(main())
