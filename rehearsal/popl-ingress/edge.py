"""Isolated foreground Nginx with certificate verification, no host service interaction."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import threading
import time

from frontend_api.admission import ClientAdmission
from frontend_api.server import ReadServer, ServiceBusy, handler
from run import emit, require

SITE = 'https://127.0.0.1:18443'
TEMPLATES = Path(__file__).resolve().parents[2]/'nginx'


def fetch(tls, peer, path, *, headers=None, method='GET', timeout=30):
    conn = http.client.HTTPSConnection('127.0.0.1',18443,timeout=timeout,context=tls,
                                      source_address=(peer,0))
    try:
        conn.request(method,path,headers={'Connection':'close','Sec-Fetch-Site':'same-origin',
                                         'Origin':SITE,**(headers or {})})
        response = conn.getresponse()
        size = response.getheader('Content-Length','')
        require(size.isdecimal() and len(size)<=7 and 0<int(size)<=1048576 and
                response.getheader('Transfer-Encoding') is None, 'response size')
        body = response.read(1048577)
        require(len(body)==int(size) and response.getheader('Cache-Control')=='no-store','cache or bytes')
        retry = response.headers.get_all('Retry-After',[])
        require(retry==(['10'] if response.status in (429,503) else []),'retry policy')
        return response.status, response.headers, body
    finally:
        conn.close()


def run_cmd(command,root):
    return subprocess.run(command,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,timeout=12,check=True)


@contextmanager
def proxy(root,prefix):
    require(set(os.listdir('/sys/class/net'))=={'lo'} and os.geteuid()!=0,'isolation')
    require(prefix in ('','/api') and not root.exists(),'private directory')
    root.mkdir(mode=0o700)
    # This one-use loopback certificate never leaves the private unit.
    run_cmd(['/usr/bin/openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
             '-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
             '-keyout','tls.key','-out','tls.crt'],root)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    tls.load_verify_locations(cafile=str(root/'tls.crt'))
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    require(tls.check_hostname and tls.verify_mode==ssl.CERT_REQUIRED,'TLS verification')
    conf = 'popl-api-prefixed-locations.conf' if prefix else 'popl-api-locations.conf'
    for name in ('popl-api-http.conf','popl-api-common.conf',conf):
        content = (TEMPLATES/name).read_text().replace('/etc/nginx/popl/',str(root)+'/')
        content = content.replace('/var/log/nginx/',str(root)+'/')
        (root/name).write_text(content)
    (root/'nginx.conf').write_text('''daemon off;
master_process off;
worker_processes 1;
error_log stderr crit;
pid lab.pid;
events { worker_connections 128; }
http {
    access_log off;
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fastcgi;
    scgi_temp_path scgi;
    uwsgi_temp_path uwsgi;
    include popl-api-http.conf;
    server {
        listen 127.0.0.1:18443 ssl;
        server_name localhost;
        ssl_certificate tls.crt;
        ssl_certificate_key tls.key;
        ssl_protocols TLSv1.2 TLSv1.3;
        include ''' + conf + ''';
        location / { return 404; }
    }
}
''')
    cmd=['/usr/sbin/nginx','-p',str(root)+'/','-c',str(root/'nginx.conf'),'-e','stderr']
    run_cmd(cmd+['-t'],root)
    proc=subprocess.Popen(cmd,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            require(proc.poll() is None,'nginx startup')
            try:
                with socket.create_connection(('127.0.0.1',18443),timeout=.5) as conn:
                    with tls.wrap_socket(conn,server_hostname='127.0.0.1') as channel:
                        emit('tls',prefix=prefix,version=channel.version(),verified=True)
                        break
            except ConnectionRefusedError:
                time.sleep(.05)
        else:
            raise TimeoutError('listener')
        yield tls
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        require(proc.returncode==0,'nginx shutdown')


def logs(root):
    data = (root/'popl-api-access.log').read_bytes()
    require(len(data)<100000 and not (root/'popl-api-error.log').stat().st_size,'log bounds')
    lines = [json.loads(row) for row in data.splitlines()]
    for row in lines:
        require(set(row)=={'event','status','elapsed','upstream_status','rate','connections'}
                and row['event']=='api_edge' and type(row['status']) is int
                and type(row['elapsed']) in (int,float) and re.fullmatch(r'|[0-9]{3}',row['upstream_status'])
                and all(row[k] in ('','PASSED','REJECTED') for k in ('rate','connections')),'log schema')
    return lines


class Controlled:
    def __init__(self):
        self.started=threading.Barrier(3)
        self.release=threading.Event()
        self.busy=False

    def protocol(self):
        if self.busy:
            raise ServiceBusy('controlled')
        self.started.wait(5)
        require(self.release.wait(5),'held request')
        return {'ok':True}


def controls(root,prefix):
    stub = Controlled()
    policy = ClientAdmission()
    peer='127.0.0.3'
    route=prefix+'/v1/protocol'
    with ReadServer(('127.0.0.1',8787),handler(stub),admission=policy,proxy_origin=SITE) as server:
        thread=threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
        thread.start()
        try:
            with proxy(root,prefix) as tls:
                with ThreadPoolExecutor(2) as pool:
                    jobs=[pool.submit(fetch,tls,peer,route) for _ in range(2)]
                    try:
                        stub.started.wait(5)
                        code,_,_=fetch(tls,peer,route)
                        require(code==429,'two active cap')
                    finally:
                        stub.release.set()
                    good=[j.result() for j in jobs]
                    require(all(s==200 and json.loads(b)=={'ok':True} for s,_,b in good),'healthy')
                held=[policy.acquire(peer) for _ in range(2)]
                try:
                    code,_,body=fetch(tls,peer,route,headers={'X-PoPL-Client-IP':'127.0.0.7'})
                    require(code==429 and json.loads(body)['error']=='client_busy','upstream quota')
                finally:
                    for done in held:
                        done()
                stub.busy=True
                require(fetch(tls,peer,route)[0]==503,'busy')
                require(fetch(tls,peer,route,headers={'Origin':'https://example.invalid'})[0]==403,'origin')
                require(fetch(tls,peer,route,method='POST')[0]==405,'method')
                require(fetch(tls,peer,prefix+'/v1/nfts/1/card')[0]==404,'incomplete card')
                nosniff=good[0][1].get_all('X-Content-Type-Options',[])
        finally:
            server.shutdown()
            thread.join(3)
    lines=logs(root)
    require(len(lines)==8 and sum(r['connections']=='REJECTED' and r['status']==429 for r in lines)==1
            and sum(r['upstream_status']=='429' for r in lines)==1,'edge outcomes')
    emit('control',prefix=prefix,nosniff_count=len(nosniff),statuses=sorted(r['status'] for r in lines),
         edge_retry=10,upstream_retry=10,log_fields=len(lines[0]))
    require(nosniff==['nosniff'],'response headers')
