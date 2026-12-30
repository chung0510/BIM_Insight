import { spawn } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { realpath, rm } from 'node:fs/promises';
import { dirname, isAbsolute, relative, resolve } from 'node:path';
import { randomUUID } from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const directory = resolve(root, 'data/inspections');
const invalid = () => new Error('Invalid local processor connection.');

export function parseConnection(line) {
  if (typeof line !== 'string' || Buffer.byteLength(line) > 4096) throw invalid();
  let value;
  try { value = JSON.parse(line); } catch { throw invalid(); }
  const port = typeof value?.base_url === 'string' && /^http:\/\/127\.0\.0\.1:([1-9][0-9]{0,4})$/.exec(value.base_url);
  if (!port || Number(port[1]) > 65535 || typeof value.token !== 'string' || !/^[A-Za-z0-9_-]{32,256}$/.test(value.token)) throw invalid();
  return {base_url:value.base_url, token:value.token};
}

export function parseArguments(args) {
  const options = {};
  for (let index=0; index<args.length; index++) {
    if (args[index] === '--check' && !options.check) options.check = true;
    else if (args[index] === '--app' && !options.app && args[index+1] && isAbsolute(args[index+1])) options.app = args[++index];
    else throw new Error('Usage: npm run gateway -- --app "C:\\absolute\\BIM_Insight.exe" or --check');
  }
  if (!options.check && !options.app) throw new Error('Select the installed app with --app, or use --check.');
  return options;
}

function handshake(child) {
  return new Promise((done, reject) => {
    let buffer = '';
    const timer = setTimeout(() => finish(new Error('Local processor startup timed out.')), 15000);
    function finish(error, connection) {
      clearTimeout(timer);
      child.removeListener('error', failed); child.removeListener('exit', exited);
      child.stdout.removeListener('data', receive); child.stdout.resume();
      if (error) reject(error); else done(connection);
    }
    function failed() { finish(new Error('Cannot start the workspace processor.')); }
    function exited() { finish(new Error('Workspace processor stopped before startup.')); }
    function receive(chunk) {
      buffer += chunk.toString('utf8');
      const newline = buffer.indexOf('\n');
      const line = newline < 0 ? buffer : buffer.slice(0,newline);
      if (Buffer.byteLength(line) > 4096) { finish(invalid()); return; }
      if (newline >= 0) {
        try { finish(null,parseConnection(line)); } catch (error) { finish(error); }
      }
    }
    child.once('error',failed); child.once('exit',exited); child.stdout.on('data',receive);
  });
}

async function ready(connection, interrupted) {
  const deadline = Date.now()+15000;
  while (Date.now()<deadline) {
    if (interrupted()) throw new Error('Gateway launch cancelled.');
    try {
      const options = {headers:{authorization:`Bearer ${connection.token}`},redirect:'error',signal:AbortSignal.timeout(1500)};
      const response = await fetch(`${connection.base_url}/api/health`,options);
      if (response.ok) {
        const health = await response.json();
        const status = await fetch(`${connection.base_url}/api/ready`,options);
        if (!status.ok || (await status.json()).status !== 'ready') throw new Error('Gateway dependencies are not ready.');
        return {file_inspection:health?.capabilities?.file_inspection === true};
      }
    } catch { /* Server startup may finish just after the source-bound handshake. */ }
    await new Promise(done=>setTimeout(done,150));
  }
  throw new Error('Gateway readiness failed. Check the local MongoDB and private service configuration.');
}

async function stopOwned(child) {
  if (!child || child.exitCode !== null || child.signalCode !== null || !child.pid) return;
  const ended = new Promise(done=>child.once('exit',done));
  if (process.platform === 'win32') {
    const killer = spawn('taskkill',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});
    await new Promise(done=>{killer.once('error',done);killer.once('exit',done);});
  } else child.kill();
  if (child.exitCode === null && child.signalCode === null) child.kill();
  await ended;
}

async function cleanupSession(sessionId) {
  try {
    const base = await realpath(directory);
    const withinWorkspace = relative(root,base);
    if (withinWorkspace.startsWith('..') || isAbsolute(withinWorkspace)) return;
    const temporary = await realpath(resolve(base,'tmp'));
    const target = await realpath(resolve(temporary,sessionId));
    if (relative(base,temporary).toLowerCase() === 'tmp' && dirname(target) === temporary && relative(temporary,target) === sessionId) {
      await rm(target,{recursive:true,force:true,maxRetries:10,retryDelay:100});
    }
  } catch (error) {
    if (error.code !== 'ENOENT') console.warn('Owned temporary session will be recovered at the next start.');
  }
}

export async function launchGateway(options, {spawnProcess=spawn, environment=process.env}={}) {
  const python = resolve(root,process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python');
  if (!existsSync(python)) throw new Error('Install the backend .venv in this workspace first.');
  if (!options.check && (!options.app || !isAbsolute(options.app) || !/\.exe$/i.test(options.app) || !existsSync(options.app) || !statSync(options.app).isFile())) {
    throw new Error('Provide the absolute path of an installed Windows executable with --app.');
  }
  const sessionId = `session-${process.pid}-${randomUUID()}`;
  let backend, app, interrupted=false, cancel;
  const cancelled = new Promise((_,reject)=>{cancel=()=>{interrupted=true;reject(new Error('Gateway launch cancelled.'));};});
  // The cancellation promise may settle during startup before the app wait consumes it.
  cancelled.catch(()=>{});
  process.once('SIGINT',cancel); process.once('SIGTERM',cancel);
  try {
    backend = spawnProcess(python,['-m','app','--desktop','--parent-pid',String(process.pid)],{
      cwd:root,windowsHide:true,stdio:['ignore','pipe','ignore'],
      env:{...environment,PYTHONPATH:resolve(root,'backend'),BIM_DATA_DIR:directory,BIM_SESSION_ID:sessionId},
    });
    const connection = await Promise.race([handshake(backend),cancelled]);
    const capabilities = await Promise.race([ready(connection,()=>interrupted),cancelled]);
    if (backend.exitCode !== null || backend.signalCode !== null) throw new Error('Workspace processor stopped.');
    if (options.check) return {status:'ready',deployment:'trusted_local_gateway',capabilities};
    const clientEnvironment = {...environment};
    for (const name of Object.keys(clientEnvironment)) {
      if (/SUPABASE/i.test(name)) delete clientEnvironment[name];
    }
    app = spawnProcess(options.app,[],{
      cwd:dirname(options.app),windowsHide:false,stdio:'ignore',
      env:{...clientEnvironment,BIM_TRUSTED_GATEWAY_URL:connection.base_url,BIM_TRUSTED_GATEWAY_TOKEN:connection.token},
    });
    await Promise.race([new Promise((done,reject)=>{
      app.once('error',()=>reject(new Error('Cannot launch the installed desktop app.')));
      app.once('exit',code=>code===0?done():reject(new Error('The installed desktop app stopped with an error.')));
      backend.once('exit',()=>reject(new Error('Workspace processor stopped while the app was open.')));
    }),cancelled]);
    return {status:'closed',deployment:'trusted_local_gateway'};
  } finally {
    process.removeListener('SIGINT',cancel); process.removeListener('SIGTERM',cancel);
    // A cancelled gateway must preserve any still-open app window and its user work.
    if (app && app.exitCode === null && app.signalCode === null) app.unref();
    await stopOwned(backend);
    await cleanupSession(sessionId);
  }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  try { console.log(JSON.stringify(await launchGateway(parseArguments(process.argv.slice(2))))); }
  catch (error) { console.error(error.message); process.exitCode=1; }
}
