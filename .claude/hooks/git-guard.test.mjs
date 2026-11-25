// Tests for git-guard.mjs. Run: node --test ".claude/hooks/*.test.mjs"
// `judge()` is tested with `branch` stubbed, on a fixed win32 layout, so the cases don't depend on
// this machine's git state. A few end-to-end cases run the hook as a process against a temporary
// repository, to cover stdin, the exit codes and the real branch lookup.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

import { judge, toNativePath } from './git-guard.mjs';

const W = path.win32;
// Directory -> branch. Anything else is "not a repository" (null).
const LAYOUT = {
  'C:\\repo': 'main',
  'C:\\repo\\sub': 'main',
  'C:\\feat': 'feat/x',
  'C:\\try': 'scratch/guard-try',
  'C:\\detached': '',
};
function stubBranch(layout = LAYOUT) {
  const m = new Map(Object.entries(layout).map(([k, v]) => [W.resolve(k), v]));
  return (dir) => (m.has(dir) ? m.get(dir) : null);
}
function run(command, { cwd = 'C:\\repo', shell = 'bash', layout } = {}) {
  return judge(command, { cwd, shell, branch: stubBranch(layout), platform: 'win32', home: 'C:\\Users\\me' });
}
const blocked = (cmd, opts) => run(cmd, opts).length > 0;

function expectBlocked(cases, opts) {
  for (const cmd of cases) {
    it(`blocks: ${cmd}`, () => assert.ok(blocked(cmd, opts), `expected a block for: ${cmd}`));
  }
}
function expectAllowed(cases, opts) {
  for (const cmd of cases) {
    it(`allows: ${cmd}`, () => assert.deepEqual(run(cmd, opts), [], `expected no block for: ${cmd}`));
  }
}

describe('pushing main, from anywhere', () => {
  expectBlocked([
    'git push origin main',
    'git push -u origin main',
    'git push --set-upstream origin main',
    'git push origin HEAD:main',
    'git push origin feat/x:main',
    'git push origin HEAD:refs/heads/main',
    'git push origin refs/heads/main',
    'git push origin feat/x main',
    'git -C . push origin main',
    'git -c core.askPass=x push origin main',
    'git push origin main 2>&1',
  ], { cwd: 'C:\\feat' });
});

describe('pushing the current branch when it is main', () => {
  expectBlocked(['git push', 'git push origin', 'git push -u origin', 'git push origin HEAD']);
  expectAllowed(['git push', 'git push origin HEAD', 'git push -u origin feat/x'], { cwd: 'C:\\feat' });
});

describe('force, hooks, tags and remote deletes', () => {
  expectBlocked([
    'git push --force origin feat/x',
    'git push -f origin feat/x',
    'git push origin feat/x --force',
    'git push origin feat/x -f',
    'git push --force-with-lease origin feat/x',
    'git push origin +feat/x',
    'git push --no-verify origin feat/x',
    'git push origin --tags',
    'git push --follow-tags origin feat/x',
    'git push origin v0.3.0',
    'git push origin tag v0.3.0',
    'git push origin refs/tags/v0.3.0',
    'git push origin --delete feat/x',
    'git push origin -d feat/x',
    'git push origin :feat/x',
    'git push --mirror origin',
    'git push --all origin',
    'git push --prune origin feat/x',
    'git push origin "refs/heads/*"',
    'git commit --no-verify -m x',
    'git commit -nm x',
    'git merge --no-verify feat/y',
    'git tag v1.0.0',
    'git tag -a v1.0.0 -m release',
    'git tag -d v1.0.0',
    'git tag -f v1.0.0 HEAD',
    'git tag --delete v1.0.0',
    'git update-ref refs/tags/v1 HEAD',
    'git update-ref refs/heads/main HEAD',
    'git branch -f main origin/main',
    'git branch -D main',
    'git switch -C main',
  ], { cwd: 'C:\\feat' });
  expectAllowed([
    'git tag',
    'git tag -l "v*"',
    'git tag --list',
    'git tag --contains HEAD',
    'git tag -n',
    'git branch -d feat/old',
    'git commit -am "fix the -n flag"',
  ], { cwd: 'C:\\feat' });
});

describe('committing and merging on main', () => {
  expectBlocked([
    'git commit -m x',
    'git commit --allow-empty -m "guard try"',
    'git commit -F msg.txt',
    'git merge feat/x',
    'git merge --no-ff feat/x',
    'git cherry-pick abc123',
    'git revert HEAD',
    'git rebase origin/main',
    'git pull origin main',
    // A chained switch and commit is judged before anything runs, so it is blocked as a whole.
    'git switch -c feat/y; git commit -m x',
  ]);
  expectAllowed([
    'git pull --ff-only origin main',
    'git merge --abort',
    'git switch main',
    'git switch -c feat/y',
    'git fetch --prune origin',
    'git status',
    'git branch --merged origin/main',
  ]);
  expectAllowed(['git commit -m x', 'git merge --no-ff feat/x-c1'], { cwd: 'C:\\feat' });
  expectAllowed(['git commit -m x'], { cwd: 'C:\\detached' });
  expectAllowed(['git commit -m x'], { cwd: 'C:\\not-a-repo' });
});

describe('gh: the never-list', () => {
  expectBlocked([
    'gh pr merge 12',
    'gh pr merge 12 --merge --delete-branch',
    'gh pr -R o/r merge 12',
    'gh release create v1.0.0',
    'gh release upload v1 a.exe', // G5
    'gh release edit v1 --draft',
    'gh release delete v1',
    'gh repo edit --delete-branch-on-merge',
    'gh repo delete o/r --yes',
    'gh repo rename x',
    'gh repo archive',
    'gh secret set TOKEN',
    'gh variable delete X',
    'gh workflow disable ci.yml',
    'gh api -X PATCH repos/o/r -f x=y', // G4
    'gh api --method DELETE repos/o/r/git/refs/heads/x',
    'gh api -XPUT repos/o/r/actions/permissions',
    'gh api repos/o/r/actions/permissions -F enabled=false',
    'gh api --input body.json repos/o/r',
    'gh api graphql -f query=x',
  ]);
  expectAllowed([
    'gh pr create --base main --head feat/x --body-file C:\\t\\pr.md',
    'gh pr view 12',
    'gh pr list --state all',
    'gh pr checks 12',
    'gh release list',
    'gh release view v0.2.1',
    'gh repo view',
    'gh api repos/o/r', // G4
    'gh api -X GET repos/o/r/pulls -f state=closed',
    'gh run list',
  ]);
});

describe('G1: Git Bash MSYS paths', () => {
  it('translates /c/... and /cygdrive/c/... on win32 only', () => {
    assert.equal(toNativePath('/c/Users/me', 'win32'), 'C:/Users/me');
    assert.equal(toNativePath('/cygdrive/d/x', 'win32'), 'D:/x');
    assert.equal(toNativePath('/c', 'win32'), 'C:/');
    assert.equal(toNativePath('/tmp/x', 'win32'), '/tmp/x');
    assert.equal(toNativePath('/c/Users/me', 'linux'), '/c/Users/me');
  });
  expectBlocked([
    'cd /c/repo; git commit -m x',
    'cd /c/repo && git push',
    'cd /cygdrive/c/repo/sub && git commit -m x',
    'cd "/c/repo" && git merge feat/x',
  ], { cwd: 'C:\\elsewhere' });
  expectAllowed(['cd /c/feat && git commit -m x'], { cwd: 'C:\\elsewhere' });
});

describe('G2: a program held in a variable', () => {
  expectBlocked([
    '"$GH" pr merge 12',
    '$GIT push origin main',
    '${GIT} push origin main',
  ], { cwd: 'C:\\feat' });
  expectBlocked(['& $gh pr merge 12', '& $git push origin main'], { cwd: 'C:\\feat', shell: 'powershell' });
  expectAllowed(['"$GH" pr view 12', '$GIT status'], { cwd: 'C:\\feat' });
});

describe('G3: PowerShell location changes', () => {
  const ps = { cwd: 'C:\\elsewhere', shell: 'powershell' };
  expectBlocked([
    'sl sub; git push origin main',
    'sl C:\\repo; git commit -m x',
    'Set-Location -Path C:\\repo; git commit -m x',
    'Set-Location -LiteralPath "C:\\repo"; git commit -m x',
    'Push-Location C:\\repo; git commit -m x',
    'chdir C:\\repo; git commit -m x',
    'cd C:\\repo; if ($?) { git commit -m x }',
  ], ps);
  expectAllowed(['Set-Location C:\\feat; git commit -m x'], ps);
});

describe('PowerShell forms', () => {
  const ps = { cwd: 'C:\\feat', shell: 'powershell' };
  expectBlocked([
    '& "C:\\Program Files\\GitHub CLI\\gh.exe" pr merge 12',
    'git.exe push origin main',
    '& "C:\\Program Files\\Git\\cmd\\git.exe" push origin main',
    '$out = git push origin main',
    'git push origin main 2>&1 | Out-Null',
    'iex "git push origin main"',
    'Invoke-Expression -Command "git push origin main"',
    'powershell -NoProfile -Command "git push origin main"',
    'pwsh -c "gh pr merge 12"',
    'cmd /c "git push origin main"',
    'powershell -EncodedCommand ZwBpAHQA',
  ], ps);
  expectAllowed([
    '& "C:\\Program Files\\GitHub CLI\\gh.exe" pr create --base main --head feat/x --body-file "C:\\t\\pr.md"',
    '& .\\.venv\\Scripts\\python.exe -m pytest -q 2>&1',
    '$env:PYTHONIOENCODING = "utf-8"; git status',
    'git log --oneline -5; if ($?) { git status }',
    'git commit -m "docs: git push origin main is the owner\'s"',
  ], ps);
});

describe('nesting and chaining in bash', () => {
  expectBlocked([
    'git status && git push origin main',
    'git status || git push origin main',
    'git status; git push origin main',
    'git status & git push origin main',
    '(git push origin main)',
    '{ git push origin main; }',
    'for b in a; do git push origin main; done',
    'if true; then git push origin main; fi',
    'bash -c "git push origin main"',
    'sh -lc \'git push origin main\'',
    'eval "git push origin main"',
    'echo "$(git push origin main)"',
    'x=$(git push origin main)',
    'echo `git push origin main`',
    'echo "`git push origin main`"',
    'GIT_TRACE=1 git push origin main',
    'env GIT_TRACE=1 git push origin main',
    'timeout 30 git push origin main',
    'git status\ngit push origin main',
    'git status \\\n  && git push origin main',
  ], { cwd: 'C:\\feat' });
  expectAllowed([
    'git log origin/main..HEAD', // §8.3
    'git -C . status', // §8.3
    'git diff origin/main...HEAD --stat',
    'git log --format=%h main',
    'git push origin feat/main-fix',
    'git commit -m "say git push origin main in a message"',
    "git commit -m 'git push --force origin main'",
    'echo git push origin main',
    'ls -la > out.txt 2>&1',
    'node --test .claude/hooks/',
    'cat > msg.txt <<\'EOF\'\ngit push origin main\ngh pr merge 12\nEOF\ngit commit -F msg.txt',
    'cat <<-EOF > m.txt\n\tgit push --force\n\tEOF\ngit add m.txt',
    '# git push origin main\ngit status',
  ], { cwd: 'C:\\feat' });
});

describe('directories the guard cannot know', () => {
  expectBlocked([
    'cd "$REPO" && git commit -m x',
    'git -C "$REPO" push',
    'git --git-dir=/x/.git commit -m x',
    'cd - && git commit -m x',
  ], { cwd: 'C:\\feat' });
  // An explicit topic-branch push doesn't need the branch, so an unknown directory is fine.
  expectAllowed(['cd "$REPO" && git push -u origin feat/x'], { cwd: 'C:\\feat' });
});

describe('a switch earlier in the same command', () => {
  // The whole command is judged before any of it runs, so the branch at hook time isn't enough.
  expectBlocked([
    'git switch main; git commit -m x',
    'git checkout main && git merge feat/x',
    'git switch main && git push',
    'git switch main && git push origin HEAD',
    'git switch -; git commit -m x',
    'git checkout @{-1} && git commit -m x',
    'git switch --track origin/main && git commit -m x',
    'git -C ../try switch main; git -C ../try commit --allow-empty -m "guard try"',
  ], { cwd: 'C:\\feat' });
  // The Phase B live try that got through before this rule existed:
  expectBlocked([
    'git -C ..\\try switch main; if ($?) { git -C ..\\try commit --allow-empty -m "guard try ps" }',
  ], { cwd: 'C:\\feat', shell: 'powershell' });
  expectAllowed([
    'git commit -m x; git switch main',
    'git switch feat/y && git commit -m x',
    'git checkout main -- file.txt && git commit -m x',
    'git checkout -- file.txt && git commit -m x',
    'git switch main && git pull --ff-only origin main',
  ], { cwd: 'C:\\feat' });
});

describe('the scratch clone of the Phase B live tries', () => {
  expectBlocked(['git -C ../try commit --allow-empty -m "guard try"'], {
    cwd: 'C:\\feat', layout: { ...LAYOUT, 'C:\\try': 'main' },
  });
  expectAllowed(['git -C ../try commit --allow-empty -m "guard try"'], { cwd: 'C:\\feat' });
});

// --- End to end: the hook as a process -------------------------------------------------------

const GUARD = path.join(path.dirname(fileURLToPath(import.meta.url)), 'git-guard.mjs');

function hook(input) {
  return spawnSync(process.execPath, [GUARD], { input: typeof input === 'string' ? input : JSON.stringify(input), encoding: 'utf8' });
}
function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
}

describe('end to end', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'git-guard-'));
  git(dir, 'init', '-q', '-b', 'main');

  it('blocks a commit on main with exit 2 and a message', () => {
    const r = hook({ tool_name: 'Bash', tool_input: { command: 'git commit -m x' }, cwd: dir });
    assert.equal(r.status, 2);
    assert.match(r.stderr, /git-guard blocked this command/);
    assert.match(r.stderr, /commits on `main`/);
  });
  it('blocks the PowerShell form too', () => {
    const r = hook({ tool_name: 'PowerShell', tool_input: { command: 'git commit -m x' }, cwd: dir });
    assert.equal(r.status, 2);
  });
  it('allows a commit on a topic branch', () => {
    git(dir, 'symbolic-ref', 'HEAD', 'refs/heads/feat/x'); // the repo has no commits: move HEAD itself
    const r = hook({ tool_name: 'Bash', tool_input: { command: 'git commit -m x' }, cwd: dir });
    assert.equal(r.status, 0, r.stderr);
    git(dir, 'symbolic-ref', 'HEAD', 'refs/heads/main');
  });
  it('allows other tools', () => {
    const r = hook({ tool_name: 'Read', tool_input: { file_path: 'x' }, cwd: dir });
    assert.equal(r.status, 0, r.stderr);
  });
  it('fails closed on input it cannot read', () => {
    assert.equal(hook('not json').status, 2);
    assert.equal(hook({ tool_name: 'Bash', tool_input: {}, cwd: dir }).status, 2);
  });
  it('cleans up', () => rmSync(dir, { recursive: true, force: true }));
});
