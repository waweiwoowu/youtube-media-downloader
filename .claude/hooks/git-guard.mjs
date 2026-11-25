/**
 * git-guard: a Claude Code PreToolUse hook for the Bash and PowerShell tools.
 *
 * It blocks the git and gh actions that AGENTS.md §12 keeps for the owner:
 * - committing to, merging into or pushing `main`;
 * - creating, moving, deleting or pushing tags;
 * - force-pushes, `--no-verify`, and deleting remote branches;
 * - merging a pull request;
 * - changing a GitHub release, a repository setting or an Actions setting
 *   (`gh release`, `gh repo edit`, `gh secret|variable|workflow`, `gh api` writes).
 *
 * It is a speed bump, not a security boundary: it reads the command text and never runs a shell.
 * Known gaps, which the grant covers in words only: amending or rebasing a pushed topic branch, git
 * aliases, and programs that run git for you (a script file, `python -c "subprocess..."`).
 *
 * Protocol: the hook input arrives as JSON on stdin. Exit 0 allows the command; exit 2 blocks it
 * and sends stderr back to the session. Registered in .claude/settings.json; tests:
 * `node --test ".claude/hooks/*.test.mjs"`. The pure `judge()` takes a `branch(dir)` function, so tests stub
 * git out.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const PROTECTED_BRANCH = 'main';
const MAX_DEPTH = 6;

const CD_COMMANDS = new Set(['cd', 'pushd', 'chdir', 'sl', 'set-location', 'push-location']);
const KEYWORDS = new Set(['if', 'then', 'else', 'elif', 'do', 'while', 'until', '!', 'time', 'foreach', 'try', 'finally']);
const WRAPPERS = new Set(['env', 'command', 'exec', 'nohup', 'sudo', 'builtin', 'xargs', 'nice', 'timeout', 'stdbuf', 'call']);
const POSIX_SHELLS = new Set(['bash', 'sh', 'zsh', 'dash', 'ksh']);

// ---------------------------------------------------------------------------------------------
// Paths

/** G1: on Windows, Git Bash passes MSYS paths (`/c/Users/...`, `/cygdrive/c/...`). */
export function toNativePath(p, platform) {
  if (platform !== 'win32') return p;
  const m = /^\/cygdrive\/([a-zA-Z])(\/.*)?$/.exec(p) || /^\/([a-zA-Z])(\/.*)?$/.exec(p);
  return m ? `${m[1].toUpperCase()}:${m[2] || '/'}` : p;
}

/** Resolve `target` against `base`; null when it can't be known (a variable, or an unknown base). */
export function resolveDir(base, target, o) {
  if (target === undefined || target === null) return null;
  if (/\$|%\w+%/.test(target)) return null;
  let t = target;
  if (t === '~' || t.startsWith('~/') || t.startsWith('~\\')) t = o.home + t.slice(1);
  t = toNativePath(t, o.platform);
  const P = o.platform === 'win32' ? path.win32 : path.posix;
  if (P.isAbsolute(t)) return P.resolve(t);
  if (base === null) return null;
  return P.resolve(base, t);
}

/**
 * The real branch lookup. Returns the branch name, '' for a detached HEAD, null when `dir` is not
 * a git repository, or undefined when the guard can't tell (a missing directory, git missing).
 */
export function realBranch(dir) {
  if (!existsSync(dir)) return undefined;
  const r = spawnSync('git', ['-C', dir, 'symbolic-ref', '--short', '-q', 'HEAD'], {
    encoding: 'utf8', timeout: 5000, windowsHide: true,
  });
  if (r.error) return undefined;
  if (r.status === 0) return r.stdout.trim();
  if (r.status === 1) return '';
  return null;
}

// ---------------------------------------------------------------------------------------------
// Tokenizer: words and separators, with quotes, escapes, comments, redirections and heredocs.
// Command substitutions inside double quotes (and bash backticks) are returned as `nested` text,
// to be judged as commands of their own.

function closingParen(text, open) {
  let depth = 0;
  for (let j = open; j < text.length; j++) {
    const ch = text[j];
    if (ch === "'") {
      const e = text.indexOf("'", j + 1);
      if (e < 0) return text.length;
      j = e;
    } else if (ch === '"') {
      let k = j + 1;
      while (k < text.length && text[k] !== '"') k += text[k] === '\\' ? 2 : 1;
      j = k;
    } else if (ch === '(') {
      depth++;
    } else if (ch === ')') {
      depth--;
      if (depth === 0) return j;
    }
  }
  return text.length;
}

export function tokenize(text, shell = 'bash') {
  const ps = shell === 'powershell';
  const items = [];
  const nested = [];
  const heredocs = [];
  const n = text.length;
  let word = null;
  let dropNext = false;
  let i = 0;

  const begin = () => {
    if (!word) word = { value: '', isVar: false, quoted: false };
  };
  const flush = () => {
    if (!word) return;
    if (dropNext) dropNext = false;
    else items.push({ type: 'word', value: word.value, isVar: word.isVar });
    word = null;
  };
  const sep = () => {
    flush();
    dropNext = false;
    items.push({ type: 'sep' });
  };
  const skipHeredocBodies = () => {
    while (heredocs.length) {
      const { delim, dash } = heredocs.shift();
      while (i < n) {
        let j = text.indexOf('\n', i);
        if (j < 0) j = n;
        let line = text.slice(i, j).replace(/\r$/, '');
        if (dash) line = line.replace(/^\t+/, '');
        i = j + 1;
        if (line === delim) break;
      }
    }
  };

  while (i < n) {
    const c = text[i];
    const next = text[i + 1];

    if (c === '\n' || c === '\r') {
      sep();
      i += c === '\r' && next === '\n' ? 2 : 1;
      skipHeredocBodies();
      continue;
    }
    if (c === ' ' || c === '\t') {
      flush();
      i++;
      continue;
    }
    if (c === '#' && !word) {
      while (i < n && text[i] !== '\n') i++;
      continue;
    }
    if (ps && c === '<' && next === '#') {
      const end = text.indexOf('#>', i + 2);
      i = end < 0 ? n : end + 2;
      continue;
    }
    if (!ps && c === '\\') {
      if (next === '\n') { i += 2; continue; }
      if (next === '\r' && text[i + 2] === '\n') { i += 3; continue; }
      begin();
      if (next !== undefined) word.value += next;
      i += 2;
      continue;
    }
    if (ps && c === '`') {
      if (next === '\n') { i += 2; continue; }
      if (next === '\r') { i += text[i + 2] === '\n' ? 3 : 2; continue; }
      begin();
      if (next !== undefined) word.value += next;
      i += 2;
      continue;
    }
    if (c === "'") {
      begin();
      word.quoted = true;
      let j = i + 1;
      while (j < n) {
        if (text[j] === "'") {
          if (ps && text[j + 1] === "'") { word.value += "'"; j += 2; continue; }
          break;
        }
        word.value += text[j];
        j++;
      }
      i = j + 1;
      continue;
    }
    if (c === '"') {
      begin();
      if (word.value === '' && !word.quoted && next === '$') word.isVar = true;
      word.quoted = true;
      let j = i + 1;
      while (j < n && text[j] !== '"') {
        const d = text[j];
        const e = text[j + 1];
        if (!ps && d === '\\' && e !== undefined && '$`"\\\n'.includes(e)) { word.value += e; j += 2; continue; }
        if (ps && d === '`' && e !== undefined) { word.value += e; j += 2; continue; }
        if (d === '$' && e === '(') {
          const end = closingParen(text, j + 1);
          nested.push(text.slice(j + 2, end));
          word.value += text.slice(j, end + 1);
          j = end + 1;
          continue;
        }
        if (!ps && d === '`') {
          let end = text.indexOf('`', j + 1);
          if (end < 0) end = n;
          nested.push(text.slice(j + 1, end));
          j = end + 1;
          continue;
        }
        word.value += d;
        j++;
      }
      i = j + 1;
      continue;
    }
    if (c === '$') {
      begin();
      if (word.value === '' && !word.quoted) word.isVar = true;
      if (next === '{') {
        let end = text.indexOf('}', i + 2);
        if (end < 0) end = n - 1;
        word.value += text.slice(i, end + 1);
        i = end + 1;
        continue;
      }
      if (next === '(') {
        const end = closingParen(text, i + 1);
        nested.push(text.slice(i + 2, end));
        word.value += text.slice(i, end + 1);
        i = end + 1;
        continue;
      }
      word.value += c;
      i++;
      continue;
    }
    if (!ps && c === '`') {
      begin();
      let end = text.indexOf('`', i + 1);
      if (end < 0) end = n;
      nested.push(text.slice(i + 1, end));
      word.value += text.slice(i, end + 1);
      i = end + 1;
      continue;
    }
    if (c === '&' && next === '>') { i++; continue; } // bash `&>file`: the `>` below handles it
    if (c === '&') { sep(); i += next === '&' ? 2 : 1; continue; } // `&&`, background, or the PowerShell call operator
    if (c === '|') { sep(); i += next === '|' ? 2 : 1; continue; }
    if (c === '{' && word && word.value.endsWith('@')) { // git's `@{-1}`, `HEAD@{1}`, `@{u}`
      const m = /^\{[^{}\s;|&()$]*\}/.exec(text.slice(i, i + 64));
      if (m) { word.value += m[0]; i += m[0].length; continue; }
    }
    if (c === ';' || c === '(' || c === ')' || c === '{' || c === '}') { sep(); i++; continue; }
    if (c === '>' || c === '<') {
      if (word && !word.quoted && /^(\d+|\*)$/.test(word.value)) word = null; // a file-descriptor prefix
      else flush();
      let op = c;
      i++;
      while (i < n && op.length < 3 && '<>&|'.includes(text[i])) { op += text[i]; i++; }
      if (op.startsWith('<<') && !op.startsWith('<<<')) {
        let dash = false;
        if (text[i] === '-') { dash = true; i++; }
        while (text[i] === ' ' || text[i] === '\t') i++;
        const m = /^(['"]?)([^\s'";|&<>()]+)\1/.exec(text.slice(i, i + 256));
        if (m) {
          heredocs.push({ delim: m[2], dash });
          i += m[0].length;
        }
        continue;
      }
      dropNext = true; // the redirection target is not an argument
      continue;
    }
    begin();
    word.value += c;
    i++;
  }
  flush();
  return { items, nested };
}

function segmentsOf(items) {
  const segs = [];
  let cur = [];
  for (const it of items) {
    if (it.type === 'sep') {
      if (cur.length) segs.push(cur);
      cur = [];
    } else {
      cur.push(it);
    }
  }
  if (cur.length) segs.push(cur);
  return segs;
}

function programName(word) {
  if (word.isVar) return '$';
  const v = word.value.replace(/\\/g, '/');
  return v.slice(v.lastIndexOf('/') + 1).toLowerCase().replace(/\.(exe|cmd|bat|com)$/, '');
}

// ---------------------------------------------------------------------------------------------
// Judging

/**
 * Judge a whole command. Returns a list of findings `{ reason, segment }`; empty means allow.
 * Options: shell ('bash' | 'powershell'), cwd, branch(dir), platform, home.
 */
export function judge(command, opts = {}) {
  const o = {
    shell: 'bash', platform: process.platform, home: os.homedir(), branch: realBranch, ...opts,
  };
  const findings = [];
  // Every directory the command may run git in. A branch check fails if *any* of them is `main`
  // or unknown: the guard doesn't model subshell scope, so it errs toward blocking.
  // `switched` holds, per directory, every branch an earlier `git switch` / `git checkout` in this
  // command moves to: the whole command is judged before any of it runs.
  const state = { dirs: [o.cwd ? resolveDir(null, o.cwd, o) : null], switched: new Map() };
  analyze(command, o.shell, o, state, findings, 0);
  return findings;
}

function analyze(text, shell, o, state, findings, depth) {
  if (depth > MAX_DEPTH) {
    findings.push({ reason: 'the command nests shells too deeply to judge', segment: text.slice(0, 160) });
    return;
  }
  const { items, nested } = tokenize(text, shell);
  for (const seg of segmentsOf(items)) judgeSegment(seg, shell, o, state, findings, depth);
  for (const inner of nested) analyze(inner, shell, o, state, findings, depth + 1);
}

function judgeSegment(seg, shell, o, state, findings, depth) {
  const text = seg.map((w) => w.value).join(' ');
  let w = seg;
  for (let guard = 0; w.length && guard < 32; guard++) {
    const v = w[0].value.toLowerCase();
    if (!w[0].isVar && KEYWORDS.has(v)) { w = w.slice(1); continue; }
    if (w[0].isVar && w.length > 1 && /^[-+*/]?=$/.test(w[1].value)) { w = w.slice(2); continue; } // PowerShell `$x = ...`
    if (!w[0].isVar && /^[A-Za-z_][A-Za-z0-9_]*=/.test(w[0].value)) { w = w.slice(1); continue; } // `VAR=value cmd`
    if (!w[0].isVar && WRAPPERS.has(v)) {
      w = w.slice(1);
      while (w.length && w[0].value.startsWith('-')) w = w.slice(1);
      if ((v === 'timeout' || v === 'nice') && w.length && /^[\d.]+[smhd]?$/.test(w[0].value)) w = w.slice(1);
      continue;
    }
    break;
  }
  if (!w.length) return;

  const head = w[0];
  const args = w.slice(1).map((x) => x.value);
  const prog = programName(head);
  const sub = (cmd, sh) => analyze(cmd, sh, o, state, findings, depth + 1);

  if (CD_COMMANDS.has(prog)) {
    changeDir(args, o, state);
    return;
  }
  if (POSIX_SHELLS.has(prog)) {
    const k = args.findIndex((a) => /^-[a-zA-Z]*c[a-zA-Z]*$/.test(a));
    if (k >= 0 && k + 1 < args.length) sub(args[k + 1], 'bash');
    return;
  }
  if (prog === 'powershell' || prog === 'pwsh') {
    if (args.some((a) => /^-(ec|enc|encodedcommand)$/i.test(a))) {
      findings.push({ reason: "an encoded PowerShell command can't be judged", segment: text });
      return;
    }
    const k = args.findIndex((a) => /^-(c|command)$/i.test(a));
    if (k >= 0) { sub(args.slice(k + 1).join(' '), 'powershell'); return; }
    const VALUE_FLAGS = /^-(executionpolicy|ep|windowstyle|w|version|v|workingdirectory|wd|outputformat|of|inputformat|if|configurationname)$/i;
    let j = 0;
    while (j < args.length && args[j].startsWith('-')) {
      if (/^-(file|f)$/i.test(args[j])) return; // a script file: a known gap
      j += VALUE_FLAGS.test(args[j]) ? 2 : 1;
    }
    if (j < args.length) sub(args.slice(j).join(' '), 'powershell');
    return;
  }
  if (prog === 'cmd') {
    const k = args.findIndex((a) => /^\/[ck]$/i.test(a));
    if (k >= 0) sub(args.slice(k + 1).join(' '), 'powershell');
    return;
  }
  if (prog === 'eval') { sub(args.join(' '), shell); return; }
  if (prog === 'iex' || prog === 'invoke-expression') {
    sub(args.filter((a) => !/^-command$/i.test(a)).join(' '), 'powershell');
    return;
  }
  // G2: a program held in a variable (`"$GH" pr merge`, `$GIT push`) is judged as both git and gh.
  if (prog === 'git' || prog === '$') judgeGit(args, text, o, state, findings);
  if (prog === 'gh' || prog === '$') judgeGh(args, text, findings);
}

/** G3: cd, pushd, chdir, sl, Set-Location, Push-Location (with -Path / -LiteralPath). */
function changeDir(args, o, state) {
  let target;
  let given = false;
  for (let k = 0; k < args.length; k++) {
    const a = args[k];
    if (/^-(path|literalpath|lp)$/i.test(a)) { target = args[k + 1]; given = true; break; }
    if (a === '-') { state.dirs.push(null); return; }
    if (a === '--') { target = args[k + 1]; given = true; break; }
    if (a.startsWith('-')) continue;
    target = a;
    given = true;
    break;
  }
  if (!given) target = o.home;
  const base = state.dirs[state.dirs.length - 1];
  state.dirs.push(resolveDir(base, target, o));
}

/**
 * 'main' if any directory is, or may by then be, on `main`; 'unknown' if any can't be told; else
 * null. A directory's candidates are its branch now plus every branch the command switched it to
 * earlier: a chained switch can fail, so the guard keeps them all.
 */
function branchState(dirs, o, state) {
  let unknown = false;
  for (const d of new Set(dirs)) {
    if (d === null) { unknown = true; continue; }
    let b;
    try { b = o.branch(d); } catch { b = undefined; }
    const candidates = [b, ...(state.switched.get(d) ?? [])];
    if (candidates.includes(PROTECTED_BRANCH)) return 'main';
    if (candidates.includes(undefined)) unknown = true;
  }
  return unknown ? 'unknown' : null;
}

/** The branch a `git switch` / `git checkout` moves to: a name, '' (detached), undefined (unknown), or null (none). */
function switchTarget(cmd, rest) {
  const tracking = rest.includes('-t') || rest.includes('--track');
  const name = (t) => {
    if (t === undefined) return undefined;
    const short = t.replace(/^refs\/heads\//, '');
    return tracking && short.includes('/') ? short.slice(short.indexOf('/') + 1) : short;
  };
  for (let k = 0; k < rest.length; k++) {
    const a = rest[k];
    if (a === '--') return null; // checkout -- <paths>
    if (['-c', '-C', '-b', '-B', '--create', '--force-create', '--orphan'].includes(a)) return name(rest[k + 1]);
    if (/^--(create|force-create|orphan)=/.test(a)) return name(a.slice(a.indexOf('=') + 1));
    if (a === '--detach' || (cmd === 'switch' && a === '-d')) return '';
    if (a === '-') return undefined;
    if (a.startsWith('-')) continue;
    if (cmd === 'checkout' && rest.slice(k + 1).includes('--')) return null; // checkout <tree-ish> -- <paths>
    return a.startsWith('@{-') ? undefined : name(a);
  }
  return null;
}

function recordSwitch(cmd, rest, dirs, state) {
  const target = switchTarget(cmd, rest);
  if (target === null) return;
  for (const d of dirs) {
    if (d === null) continue;
    if (!state.switched.has(d)) state.switched.set(d, new Set());
    state.switched.get(d).add(target);
  }
}

/** True if a short-option cluster holds `letter` before any letter that takes a value. */
function shortHas(args, letter, valueLetters) {
  for (const a of args) {
    if (!/^-[A-Za-z]+$/.test(a)) continue;
    for (const ch of a.slice(1)) {
      if (ch === letter) return true;
      if (valueLetters.includes(ch)) break;
    }
  }
  return false;
}

function judgeGit(args, text, o, state, findings) {
  const block = (reason) => findings.push({ reason, segment: text });
  let dirs = state.dirs.slice();
  let k = 0;
  for (; k < args.length; k++) {
    const a = args[k];
    if (a === '-C') {
      const t = args[++k];
      dirs = dirs.map((d) => resolveDir(d, t, o));
      continue;
    }
    if (a === '-c' || a === '--namespace' || a === '--config-env' || a === '--super-prefix') { k++; continue; }
    if (a === '--git-dir' || a === '--work-tree') { k++; dirs = [null]; continue; }
    if (a.startsWith('--git-dir=') || a.startsWith('--work-tree=')) { dirs = [null]; continue; }
    if (a.startsWith('-')) continue;
    break;
  }
  const cmd = args[k];
  const rest = args.slice(k + 1);
  if (cmd === undefined) return;

  const onMain = (what) => {
    const s = branchState(dirs, o, state);
    if (s === 'main') block(`${what} on \`main\``);
    else if (s === 'unknown') {
      block(`${what}, and the guard can't tell on which branch (a variable or a missing directory); run it from the repo with a literal path`);
    }
  };

  switch (cmd) {
    case 'commit':
      if (rest.includes('--no-verify') || shortHas(rest, 'n', 'mFCctSu')) block('skips the hooks (`git commit --no-verify`)');
      onMain('commits');
      break;
    case 'merge':
      if (rest.includes('--abort') || rest.includes('--quit')) break;
      if (rest.includes('--no-verify')) block('skips the hooks (`git merge --no-verify`)');
      onMain('merges');
      break;
    case 'cherry-pick':
    case 'revert':
    case 'am':
    case 'rebase':
      if (rest.some((a) => ['--abort', '--quit', '--skip'].includes(a))) break;
      onMain(`adds or rewrites commits (\`git ${cmd}\`)`);
      break;
    case 'pull':
      if (rest.includes('--ff-only')) break;
      onMain('pulls without `--ff-only`, which can make a merge commit,');
      break;
    case 'push':
      judgePush(rest, dirs, o, state, block);
      break;
    case 'tag':
      judgeTag(rest, block);
      break;
    case 'update-ref':
      if (rest.some((a) => a === `refs/heads/${PROTECTED_BRANCH}` || a.startsWith('refs/tags/'))) block('moves `main` or a tag (`git update-ref`)');
      break;
    case 'branch':
      if (rest.includes(PROTECTED_BRANCH) && rest.some((a) => /^(-[a-zA-Z]*[fdDmMcC][a-zA-Z]*|--force|--delete|--move|--copy)$/.test(a))) {
        block('moves, renames or deletes `main`');
      }
      break;
    case 'checkout':
    case 'switch':
      if (rest.some((a, idx) => /^(-B|-C|--force-create)$/.test(a) && rest[idx + 1] === PROTECTED_BRANCH)) block('resets `main`');
      recordSwitch(cmd, rest, dirs, state);
      break;
    default:
      break;
  }
}

function judgePush(rest, dirs, o, state, block) {
  const pos = [];
  for (let k = 0; k < rest.length; k++) {
    const a = rest[k];
    if (a === '--') { pos.push(...rest.slice(k + 1)); break; }
    if (a.startsWith('--')) {
      const name = a.split('=')[0];
      if (['--force', '--force-with-lease', '--force-if-includes'].includes(name)) block('force-pushes');
      else if (name === '--no-verify') block('skips the pre-push hook (`--no-verify`)');
      else if (name === '--tags' || name === '--follow-tags') block('pushes tags');
      else if (['--mirror', '--all', '--branches'].includes(name)) block('pushes every branch, `main` included');
      else if (name === '--prune') block('deletes remote branches (`--prune`)');
      else if (name === '--delete') block('deletes a remote branch');
      else if (!a.includes('=') && ['--push-option', '--repo', '--receive-pack', '--exec'].includes(name)) k++;
      continue;
    }
    if (a.startsWith('-') && a.length > 1) {
      const letters = a.slice(1);
      if (letters.includes('f')) block('force-pushes');
      if (letters.includes('d')) block('deletes a remote branch');
      if (letters.endsWith('o')) k++;
      continue;
    }
    pos.push(a);
  }

  const current = (what) => {
    const s = branchState(dirs, o, state);
    if (s === 'main') block(`${what}, which is \`main\``);
    else if (s === 'unknown') block(`${what}, which the guard can't identify`);
  };
  const refspecs = pos.slice(1);
  if (refspecs.length === 0) { current('pushes the current branch'); return; }
  for (const r of refspecs) {
    if (r.startsWith('+')) { block('force-pushes (a `+` refspec)'); continue; }
    if (r === 'tag') { block('pushes a tag'); continue; }
    const colon = r.indexOf(':');
    const src = colon < 0 ? r : r.slice(0, colon);
    const dst = colon < 0 ? null : r.slice(colon + 1);
    if (colon >= 0 && src === '') { block('deletes a remote branch (`:branch`)'); continue; }
    const target = dst ?? src;
    if (target.replace(/^refs\/heads\//, '') === PROTECTED_BRANCH) { block('pushes to `main`'); continue; }
    if (target.startsWith('refs/tags/') || src.startsWith('refs/tags/')) { block('pushes a tag'); continue; }
    if (dst === null && /^v\d/.test(src)) { block(`pushes \`${src}\`, which looks like a tag`); continue; }
    if (target.includes('*')) { block('pushes a wildcard refspec, which can include `main`'); continue; }
    if (dst === null && (src === 'HEAD' || src === '@')) current('pushes `HEAD`');
  }
}

function judgeTag(rest, block) {
  const WRITE_LONG = ['--annotate', '--sign', '--no-sign', '--delete', '--force', '--local-user', '--message', '--file', '--edit', '--create-reflog', '--trailer'];
  const OPTIONAL_VALUE = ['--contains', '--no-contains', '--points-at', '--merged', '--no-merged', '--sort', '--format', '--color', '--column'];
  let listing = false;
  const pos = [];
  for (let k = 0; k < rest.length; k++) {
    const a = rest[k];
    if (/^-n\d*$/.test(a)) continue;
    if (/^-[A-Za-z]+$/.test(a)) {
      if (/[adfsumFe]/.test(a.slice(1))) { block('creates, moves or deletes a tag'); return; }
      if (/[lv]/.test(a.slice(1))) listing = true;
      continue;
    }
    if (a.startsWith('--')) {
      const name = a.split('=')[0];
      if (WRITE_LONG.includes(name)) { block('creates, moves or deletes a tag'); return; }
      if (name === '--list' || name === '--verify') listing = true;
      if (!a.includes('=') && OPTIONAL_VALUE.includes(name) && rest[k + 1] !== undefined && !rest[k + 1].startsWith('-')) k++;
      continue;
    }
    pos.push(a);
  }
  if (pos.length && !listing) block('creates a tag');
}

function judgeGh(args, text, findings) {
  const block = (reason) => findings.push({ reason, segment: text });
  const pos = [];
  for (let k = 0; k < args.length && pos.length < 2; k++) {
    const a = args[k];
    if (a === '-R' || a === '--repo' || a === '--hostname') { k++; continue; }
    if (a.startsWith('-')) continue;
    pos.push(a.toLowerCase());
  }
  const [cmd, sub] = pos;
  if (cmd === 'pr' && sub === 'merge') block('merges a pull request');
  if (cmd === 'release' && sub !== undefined && !['list', 'ls', 'view'].includes(sub)) block(`changes a GitHub release (\`gh release ${sub}\`)`);
  if (cmd === 'repo' && ['edit', 'delete', 'rename', 'archive', 'unarchive'].includes(sub)) block(`changes a repository setting (\`gh repo ${sub}\`)`);
  if ((cmd === 'secret' || cmd === 'variable') && ['set', 'delete', 'remove'].includes(sub)) block(`changes an Actions setting (\`gh ${cmd} ${sub}\`)`);
  if (cmd === 'workflow' && (sub === 'enable' || sub === 'disable')) block(`changes an Actions setting (\`gh workflow ${sub}\`)`);
  if (cmd === 'api') judgeApi(args, block);
}

/** G4: `gh api` reads are fine; a non-GET method, or fields without an explicit GET, write. */
function judgeApi(args, block) {
  let method = null;
  let fields = false;
  for (let k = 0; k < args.length; k++) {
    const a = args[k];
    if (a === '-X' || a === '--method') method = (args[k + 1] ?? '').toUpperCase();
    else if (a.startsWith('--method=')) method = a.slice(9).toUpperCase();
    else if (/^-X./.test(a)) method = a.slice(2).toUpperCase();
    if (/^(-f|-F|--field|--raw-field|--input)$/.test(a) || /^--(field|raw-field|input)=/.test(a) || /^-[fF]./.test(a)) fields = true;
  }
  if (method !== null && method !== 'GET') block(`writes to GitHub (\`gh api\` with method ${method})`);
  else if (method === null && fields) block('writes to GitHub (`gh api` with fields or `--input` defaults to POST)');
}

// ---------------------------------------------------------------------------------------------
// The hook entry point

export function formatBlock(findings) {
  const lines = ['git-guard blocked this command: AGENTS.md §12 keeps this action for the owner.'];
  const seen = new Set();
  for (const f of findings) {
    const key = `${f.reason}\u0000${f.segment}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const seg = f.segment.length > 160 ? `${f.segment.slice(0, 157)}...` : f.segment;
    lines.push(`- ${f.reason}: ${seg}`);
  }
  lines.push('Stop and ask the owner for it by name. Do not rephrase the command to get past the guard.');
  lines.push('A false positive? Say so to the owner; the guard is .claude/hooks/git-guard.mjs.');
  return `${lines.join('\n')}\n`;
}

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  return Buffer.concat(chunks).toString('utf8');
}

function failClosed(message) {
  process.stderr.write(`git-guard: ${message}; failing closed. Fix or remove the hook (docs/contributing.md#agent-git-guard).\n`);
  process.exit(2);
}

export async function main() {
  try {
    let input;
    try {
      input = JSON.parse(await readStdin());
    } catch {
      failClosed('the hook input is not JSON');
      return;
    }
    const tool = String(input?.tool_name ?? '');
    if (tool !== 'Bash' && tool !== 'PowerShell') process.exit(0);
    const command = input?.tool_input?.command;
    if (typeof command !== 'string') {
      failClosed(`no command in the ${tool} hook input`);
      return;
    }
    const findings = judge(command, {
      shell: tool === 'PowerShell' ? 'powershell' : 'bash',
      cwd: input.cwd || process.cwd(),
    });
    if (findings.length === 0) process.exit(0);
    process.stderr.write(formatBlock(findings));
    process.exit(2);
  } catch (err) {
    failClosed(`internal error (${err?.message ?? err})`);
  }
}

// Run only as the hook itself, never when a test imports this module.
if (path.basename(process.argv[1] ?? '').toLowerCase() === 'git-guard.mjs') main();
