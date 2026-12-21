#!/usr/bin/env node
// ChatCut Desktop 本地 MCP 命令行桥接（供豆包 Agent 在 PowerShell 里调用）
// 用法:
//   node chatcut_mcp.mjs tools [filter]
//   node chatcut_mcp.mjs describe <tool>
//   node chatcut_mcp.mjs call <tool> '<json args>'
//   node chatcut_mcp.mjs call <tool> --file args.json
//   echo {json} | node chatcut_mcp.mjs call <tool> -
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const launcher = process.env.CHATCUT_MCP_CMD || path.join(process.env.APPDATA || '', 'ChatCut', 'chatcut-mcp.cmd');
const TIMEOUT_MS = Number(process.env.CHATCUT_MCP_TIMEOUT_MS || 180000);

function fail(msg) { console.error(msg); process.exit(2); }

const argv = process.argv.slice(2);
const cmd = argv[0];
if (!cmd || cmd === '-h' || cmd === '--help') {
  console.log('usage: tools [filter] | describe <tool> | call <tool> <json|--file path|->');
  process.exit(0);
}

if (!existsSync(launcher)) fail('找不到 ChatCut MCP 启动器: ' + launcher);

const child = spawn(process.env.ComSpec || 'cmd.exe', ['/d', '/s', '/c', `"${launcher}"`], {
  stdio: ['pipe', 'pipe', 'pipe'],
  windowsHide: true,
  windowsVerbatimArguments: true,
});

let buf = '';
let nextId = 1;
const pending = new Map();
const stderrChunks = [];

child.stderr.on('data', d => stderrChunks.push(d.toString()));
child.on('error', e => { console.error('spawn error: ' + e.message); process.exit(2); });
child.on('exit', (code, sig) => {
  if (pending.size) {
    for (const [, p] of pending) p.reject(new Error(`ChatCut MCP 进程提前退出 code=${code} sig=${sig}: ${stderrChunks.join('').slice(-800)}`));
  }
});

child.stdout.on('data', chunk => {
  buf += chunk.toString('utf8');
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    let msg;
    try { msg = JSON.parse(line); } catch { continue; }
    if (msg.id !== undefined && pending.has(msg.id)) {
      const p = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) p.reject(new Error('JSON-RPC error ' + JSON.stringify(msg.error)));
      else p.resolve(msg.result);
    }
  }
});

function send(method, params, isNotification = false) {
  return new Promise((resolve, reject) => {
    let id;
    const payload = { jsonrpc: '2.0', method };
    if (params !== undefined) payload.params = params;
    if (!isNotification) { id = nextId++; payload.id = id; pending.set(id, { resolve, reject }); }
    child.stdin.write(JSON.stringify(payload) + '\n');
    if (isNotification) resolve();
  });
}

const timer = setTimeout(() => {
  console.error('ChatCut MCP 调用超时 (' + TIMEOUT_MS + 'ms)');
  try { child.kill(); } catch {}
  process.exit(3);
}, TIMEOUT_MS);
timer.unref?.();

async function handshake() {
  const init = await send('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {},
    clientInfo: { name: 'doubao-agent-cli', version: '1.0.0' },
  });
  await send('notifications/initialized', undefined, true);
  return init;
}

function contentToText(result) {
  const out = [];
  if (!result) return '';
  if (Array.isArray(result.content)) {
    for (const c of result.content) {
      if (c.type === 'text') out.push(c.text);
      else if (c.type === 'image' || c.type === 'audio') {
        const dir = path.join(os.tmpdir(), 'chatcut-mcp-media');
        mkdirSync(dir, { recursive: true });
        const ext = c.mimeType && c.mimeType.includes('png') ? '.png' : c.mimeType && c.mimeType.includes('jpeg') ? '.jpg' : '.bin';
        const f = path.join(dir, `media-${Date.now()}-${Math.random().toString(36).slice(2, 8)}${ext}`);
        writeFileSync(f, Buffer.from(c.data, 'base64'));
        out.push(`[${c.type} 已保存: ${f}]`);
      } else out.push(JSON.stringify(c));
    }
  }
  if (typeof result.structuredContent !== 'undefined') {
    out.push('--- structuredContent ---');
    out.push(JSON.stringify(result.structuredContent, null, 2));
  }
  return out.join('\n');
}

try {
  await handshake();
  if (cmd === 'tools') {
    const filter = (argv[1] || '').toLowerCase();
    const r = await send('tools/list', {});
    const tools = r.tools || [];
    for (const t of tools) {
      if (filter && !t.name.toLowerCase().includes(filter)) continue;
      const desc = (t.description || '').replace(/\s+/g, ' ').trim();
      console.log(`${t.name} — ${desc.slice(0, 110)}`);
    }
    console.log(`共 ${tools.length} 个工具`);
  } else if (cmd === 'describe') {
    const name = argv[1];
    if (!name) fail('缺少工具名');
    const r = await send('tools/list', {});
    const t = (r.tools || []).find(x => x.name === name);
    if (!t) fail('没有找到工具 ' + name);
    console.log('name: ' + t.name);
    console.log('description: ' + (t.description || ''));
    console.log('inputSchema: ' + JSON.stringify(t.inputSchema, null, 2));
  } else if (cmd === 'call') {
    const name = argv[1];
    if (!name) fail('缺少工具名');
    let raw = '';
    if (!argv[2]) raw = '{}';
    else if (argv[2] === '-') raw = readFileSync(0, 'utf8');
    else if (argv[2] === '--file') raw = readFileSync(argv[3], 'utf8');
    else raw = argv[2];
    const args = raw.trim() ? JSON.parse(raw) : {};
    const r = await send('tools/call', { name, arguments: args });
    const text = contentToText(r);
    if (r && r.isError) {
      console.error(text || JSON.stringify(r));
      process.exitCode = 1;
    } else {
      console.log(text);
    }
  } else {
    fail('未知子命令: ' + cmd);
  }
} catch (e) {
  console.error(e.message || e);
  process.exitCode = 1;
} finally {
  try { child.stdin.end(); } catch {}
  try { child.kill(); } catch {}
  setTimeout(() => process.exit(process.exitCode || 0), 200);
}