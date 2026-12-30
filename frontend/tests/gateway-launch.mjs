import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, realpath, rm, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { parseConnection, parseArguments, launchGateway } from '../../scripts/gateway.mjs';

const token = 'abcdefghijklmnopqrstuvwxyz1234567890';
const handshake = JSON.stringify({base_url:'http://127.0.0.1:12345',token});
assert.equal(parseConnection(handshake).token, token);
for (const value of [
  'bad json', JSON.stringify({base_url:'https://example.com',token}),
  JSON.stringify({base_url:'http://localhost:12',token}),
  JSON.stringify({base_url:'http://127.0.0.1:+12',token}),
  JSON.stringify({base_url:'http://127.0.0.1:65536',token}),
  JSON.stringify({base_url:'http://127.0.0.1:0',token}),
  JSON.stringify({base_url:'http://127.0.0.1:12345/',token}),
  JSON.stringify({base_url:'http://127.0.0.1:12345',token:'short'}),
  JSON.stringify({base_url:'http://127.0.0.1:12345',token:12}),
  JSON.stringify({base_url:'http://127.0.0.1:12345',token:'a'.repeat(32)+'\n'}),
  ' '.repeat(4097) + handshake,
]) assert.throws(() => parseConnection(value));
assert.deepEqual(parseArguments(['--check']), {check:true});
for (const args of [[], ['--app'], ['--app','relative.exe'], ['--check','--check'], ['--unknown']]) {
  assert.throws(() => parseArguments(args));
}

const directory = await mkdtemp(resolve('.local/revit65-plan-completion-20261124/gateway-test-'));
const worker = resolve(directory,'worker.mjs');
const appFixture = resolve(directory,'app.mjs');
const executable = resolve(directory,'installed.exe');
const record = resolve(directory,'app-record.json');
await writeFile(executable,'fixture; never executed');
await writeFile(worker, `
import {createServer} from 'node:http';
const token=${JSON.stringify(token)};
const server=createServer((req,res)=>{
  res.setHeader('content-type','application/json');
  if(req.url==='/api/ready' && req.headers.authorization!=='Bearer '+token){res.writeHead(401);res.end('{}');return;}
  res.end(JSON.stringify(req.url==='/api/ready'?{status:'ready',mongodb:'connected'}:{status:'ok',capabilities:{file_inspection:true}}));
});
server.listen(0,'127.0.0.1',()=>{
 if(process.argv[2]==='silent') return;
 const line=process.argv[2]==='invalid'?JSON.stringify({base_url:'https://example.com',token}):process.argv[2]==='overflow'?'x'.repeat(4097):JSON.stringify({base_url:'http://127.0.0.1:'+server.address().port,token});
 process.stdout.write(line+'\\n');
});
`);
await writeFile(appFixture, `
import {writeFile} from 'node:fs/promises';
const token=process.env.BIM_TRUSTED_GATEWAY_TOKEN;
const response=await fetch(process.env.BIM_TRUSTED_GATEWAY_URL+'/api/ready',{headers:{authorization:'Bearer '+token}});
await writeFile(process.env.GATEWAY_FIXTURE_RECORD,JSON.stringify({
 status:response.status, token_valid:/^[A-Za-z0-9_-]{32,256}$/.test(token||''),
 secret_absent:!process.env.BIM_SUPABASE_SECRET_KEY && !process.env.SUPABASE_SERVICE_ROLE_KEY,
}));
`);

const created = [];
function fakeSpawn(mode='valid') {
  return (command,args,options) => {
    const backend = command.toLowerCase().endsWith('python.exe') || command.endsWith('/python');
    if(backend) {
      assert.deepEqual(args.slice(0,3),['-m','app','--desktop']);
      assert.ok(args.includes('--parent-pid'));
      assert.equal(options.windowsHide,true);
      assert.equal(options.env.PYTHONPATH,resolve('backend'));
    } else {
      assert.equal(command,executable);
      assert.equal(options.windowsHide,false);
    }
    const child=spawn(process.execPath,backend?[worker,mode]:mode==='app_fail'?['-e','process.exit(3)']:[appFixture],options);
    created.push({child,backend});
    return child;
  };
}
async function assertWorkersStopped() {
  for(const {child,backend} of created) if(backend) {
    if(child.exitCode===null && child.signalCode===null) await new Promise(done=>child.once('exit',done));
    assert.throws(()=>process.kill(child.pid,0),'Only this launcher-owned worker should already be stopped');
  }
}
try {
  const environment={...process.env,BIM_SUPABASE_SECRET_KEY:'fixture-not-a-key',SUPABASE_SERVICE_ROLE_KEY:'fixture-not-a-key',GATEWAY_FIXTURE_RECORD:record};
  const result=await launchGateway({app:executable},{spawnProcess:fakeSpawn(),environment});
  assert.equal(result.status,'closed');
  assert.deepEqual(JSON.parse(await readFile(record,'utf8')),{status:200,token_valid:true,secret_absent:true});
  assert.equal(JSON.stringify(result).includes(token),false);
  const check=await launchGateway({check:true},{spawnProcess:fakeSpawn(),environment});
  assert.equal(check.status,'ready');
  assert.equal(check.capabilities.file_inspection,true);
  assert.equal('token' in check,false);
  for(const mode of ['invalid','overflow']) {
    const appCount=created.filter(row=>!row.backend).length;
    await assert.rejects(launchGateway({app:executable},{spawnProcess:fakeSpawn(mode),environment}));
    assert.equal(created.filter(row=>!row.backend).length,appCount);
  }
  await assert.rejects(launchGateway({app:executable},{spawnProcess:fakeSpawn('app_fail'),environment}),/desktop app stopped/);
  const appCount=created.filter(row=>!row.backend).length;
  const cancelled=launchGateway({app:executable},{spawnProcess:fakeSpawn('silent'),environment});
  setTimeout(()=>process.emit('SIGINT'),30);
  await assert.rejects(cancelled,/cancelled/);
  assert.equal(created.filter(row=>!row.backend).length,appCount);
  await assertWorkersStopped();
  console.log('PASS: strict loopback/paired CLI validation, bounded handshake, source worker startup, authenticated readiness, memory-only handoff, secret stripping, app-close and failure cleanup.');
} finally {
  for(const {child} of created) if(child.exitCode===null && child.signalCode===null) child.kill();
  const owned = await realpath(directory);
  assert.equal(dirname(owned),await realpath(resolve('.local/revit65-plan-completion-20261124')));
  await rm(owned,{recursive:true,force:true});
}
