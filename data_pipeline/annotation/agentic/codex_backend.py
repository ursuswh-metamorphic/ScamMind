"""Official CLI using existing login, read-only sandbox and no model tools."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from .provider import ProviderError, Result, classify_error
from .validators import strict_json


DISABLED = ['apps', 'plugins', 'hooks', 'shell_tool', 'unified_exec', 'multi_agent',
            'computer_use', 'browser_use', 'image_generation', 'memories', 'skill_search',
            'view_image', 'code_mode_host', 'sleep_tool', 'unbounded_connection_retries']


class CodexBackend:
    external = True

    def __init__(self, config):
        self.cfg = config['provider']
        self.binary = shutil.which(self.cfg['binary'])
        self.identity = 'codex:' + (self.cfg['model'] or 'cli-default')
        if not self.binary:
            raise ProviderError('CLI_NOT_FOUND')

    def doctor(self):
        def call(args):
            p = subprocess.run([self.binary, *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
            return p.returncode, p.stdout + p.stderr
        _, version = call(['--version'])
        code, login = call(['login', 'status'])
        _, helptext = call(['exec', '--help'])
        logged = code == 0 and 'ChatGPT' in login
        return {'version': version.strip().splitlines()[0], 'chatgpt_login': logged,
                'structured_output_supported': '--output-schema' in helptext,
                'ephemeral_supported': '--ephemeral' in helptext,
                'model_requested': self.cfg['model'], 'model_available': 'REQUIRES_LIVE_SMOKE',
                'auth_material_read_or_copied': False, 'external_service': True}

    def command(self, directory, schema, output):
        args = [self.binary, '--no-daemon', '-a', 'never', 'exec', '--ignore-user-config',
                '--sandbox', 'read-only', '--skip-git-repo-check', '--ephemeral', '--json',
                '--color', 'never', '--output-schema', str(schema), '-o', str(output),
                '-C', str(directory), '-c', 'enabled_tools=[]', '-c', 'web_search="disabled"',
                '-c', 'project_doc_max_bytes=0']
        for feature in DISABLED:
            args.extend(['--disable', feature])
        if self.cfg['model']:
            args.extend(['--model', self.cfg['model']])
        if self.cfg.get('reasoning_effort'):
            args.extend(['-c', 'model_reasoning_effort="' + self.cfg['reasoning_effort'] + '"'])
        return args + ['-']

    def infer(self, prompt, schema, deadline=None):
        # Keep the same CODEX_HOME/auth, never copy credentials or inherit API-key env vars.
        env = {k: v for k, v in os.environ.items() if k.upper() in {
            'PATH', 'SYSTEMROOT', 'WINDIR', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA',
            'TEMP', 'TMP', 'COMSPEC', 'PROGRAMDATA', 'CODEX_HOME', 'HOME', 'LANG', 'LC_ALL'}}
        started = time.monotonic()
        if deadline is not None and started >= deadline:
            raise ProviderError('DEADLINE_BEFORE_DISPATCH', {'input_tokens': 0, 'output_tokens': 0})
        with tempfile.TemporaryDirectory(prefix='scammind-annotation-') as directory:
            schemafile = Path(directory) / 'response-schema.json'
            output = Path(directory) / 'response.json'
            schemafile.write_bytes(json.dumps(schema).encode())
            proc = subprocess.Popen(self.command(directory, schemafile, output), stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            timed_out = False
            timeout = self.cfg['timeout_seconds']
            if deadline is not None:
                timeout = min(timeout, max(0.001, deadline - time.monotonic()))
            try:
                stdout, stderr = proc.communicate(prompt.encode('utf-8'), timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                proc.kill()
                stdout, stderr = proc.communicate()
            events = []
            for line in stdout.decode('utf-8', 'replace').splitlines():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            usage = None
            for e in events:
                if e.get('type') == 'turn.completed':
                    usage = e.get('usage')
                item = e.get('item', {})
                if item.get('type') in ['command_execution', 'mcp_tool_call', 'web_search', 'file_change']:
                    raise ProviderError('TOOL_EVENT_FORBIDDEN', usage)
            if timed_out:
                raise ProviderError('DEADLINE_USAGE_UNKNOWN' if deadline is not None else 'TIMEOUT_USAGE_UNKNOWN', usage)
            if proc.returncode:
                raise ProviderError(classify_error(stderr.decode('utf-8', 'replace') + '\n' + stdout.decode('utf-8', 'replace')), usage)
            if not output.exists():
                raise ProviderError('MISSING_STRUCTURED_OUTPUT', usage)
            try:
                payload = strict_json(output.read_text('utf-8'))
            except ValueError:
                raise ProviderError('INVALID_JSON', usage)
            model = re.search(r'(?m)^model:\s*([^\r\n]+)', stderr.decode('utf-8', 'replace'))
            return Result(payload, usage, model.group(1).strip() if model else self.identity,
                          round(time.monotonic() - started, 3), {'tool_events': 0, 'ephemeral': True, 'sandbox': 'read-only'})
