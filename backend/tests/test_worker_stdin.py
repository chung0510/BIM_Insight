"""Workers must start even when their parent is blocked reading a control pipe."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest


@pytest.mark.skipif(os.name!='nt',reason='Windows Python startup and inherited control-pipe regression')
def test_worker_starts_while_parent_waits_on_control_stdin(tmp_path):
    parent=tmp_path/'parent.py'
    parent.write_text(textwrap.dedent('''
        import asyncio,json,sys,threading,time
        from pathlib import Path
        from app.inspections import InspectionService
        root=Path(sys.argv[1])
        service=InspectionService(root,10,1024)
        class Request:
            async def is_disconnected(self):return False
        ready=threading.Event()
        def run():
            ready.wait();time.sleep(.3)
            output=root/'result.json'
            code="import json,sys;from pathlib import Path;Path(sys.argv[1]).write_text(json.dumps({'ok':True}))"
            result,error=asyncio.run(service.run_job(Request(),['-c',code,str(output)],output,1,command=[sys.executable],timeout=4))
            print(json.dumps({'result':result,'error':error}),flush=True)
        worker=threading.Thread(target=run)
        worker.start();ready.set()
        sys.stdin.readline()
        worker.join(10)
    '''),encoding='utf-8')
    process=subprocess.Popen([sys.executable,str(parent),str(tmp_path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        with ThreadPoolExecutor(1) as executor:
            line=executor.submit(process.stdout.readline).result(timeout=12)
        assert line,'Parent did not return worker measurements.'
        result=json.loads(line)
        assert result['error'] is None,result
        assert result['result']['ok'] is True
    finally:
        if process.poll() is None:
            process.stdin.write('stop\n');process.stdin.flush()
            try:process.wait(timeout=12)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        process.stdin.close();process.stdout.close();process.stderr.close()
