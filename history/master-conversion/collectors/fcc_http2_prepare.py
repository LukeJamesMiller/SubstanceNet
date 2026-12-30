#!/usr/bin/env python3
"""One paced HTTP/2 attempt at the existing FCC export, then native packaging."""
import hashlib
import importlib.util
from email.parser import BytesParser
from pathlib import Path
import shutil
import subprocess
import sys
import time

REVISION = '2026-12-fcc-http2-1'


def check_response(metadata, raw_headers, size, limit):
    if metadata.split() != ['2', '200']:
        raise ValueError(f'Expected HTTP/2 200, got {metadata.strip()}')
    head = raw_headers.strip().replace(b'\r\n', b'\n').split(b'\n\n')[-1]
    headers = BytesParser().parsebytes(head.partition(b'\n')[2])
    encoding = headers.get('Content-Encoding', 'identity').lower()
    if headers.get_content_type() != 'text/csv' or encoding not in {'gzip', 'identity'}:
        raise ValueError('Unexpected FCC content type or encoding')
    if not 0 < size <= limit or int(headers.get('Content-Length', size)) != size:
        raise ValueError('Empty, truncated, or oversized FCC response')
    return headers, encoding


def download(adapter, args, module, release, directory):
    receipt_path = directory / 'transfer.json'
    previous = adapter._json(receipt_path)
    if previous and previous.get('status') == 'downloaded_unverified':
        return adapter.download_fcc(args, module, release, directory)
    history = [adapter._json(p) for p in sorted(args.workspace.glob('fcc-failed-attempts/*/transfer.json'))]
    if previous:
        history.append(previous)
    if any(not entry or not adapter.retryable_fcc_transfer(entry) for entry in history):
        raise RuntimeError('FCC history contains a nontransport failure; hold for review')
    target = args.workspace / REVISION
    if target.exists():
        saved = adapter._json(target / 'transfer.json')
        if saved and saved.get('status') == 'downloaded_unverified' and saved['address'] == release['bulk_csv']:
            return adapter.download_fcc(args, module, release, target)
        raise RuntimeError(f'HTTP/2 attempt already started; evidence retained at {target}')
    used = sum(p.stat().st_size for p in args.workspace.rglob('*') if p.is_file())
    margin = module.METADATA_MARGIN_BYTES
    limit = min(module.CAP_BYTES, (adapter.FCC_WORKSPACE_BYTES - used - margin) // 2,
                (shutil.disk_usage(directory).free - max(adapter.MIN_FREE, module.RESERVE_BYTES) - margin) // 2)
    if limit <= 0:
        raise RuntimeError('No space for FCC original and Release parts')
    cooldown_path = args.workspace.parent / 'fcc-cooldown.json'
    if history:
        adapter.save_fcc_cooldown(cooldown_path, history[-1], len(history))
    cooldown = adapter.wait_fcc_cooldown(cooldown_path, 0)
    time.sleep(max(0, adapter.FCC_REQUEST_INTERVAL_SECONDS - (time.time() - cooldown.get('last_request', 0))))
    target.mkdir()
    partial = target / 'payload.part'
    head = target / 'headers.private'
    receipt_path = target / 'transfer.json'
    receipt = dict(address=release['bulk_csv'], status='started', started_utc=module.utc_now(),
                   transport='curl HTTP/2', request_headers={'Accept-Encoding': 'gzip', 'Accept': 'text/csv',
                                                           'User-Agent': module.USER_AGENT},
                   collector_sha256=module.hash_file(Path(__file__)), payload_limit_bytes=limit)
    module.write_json(receipt_path, receipt)
    adapter.common.save(cooldown_path, dict(last_request=time.time(), until=0))
    try:
        result = subprocess.run(['curl', '-q', '--http2', '--silent', '--show-error', '--fail',
                                 '--connect-timeout', '60', '--speed-limit', '1', '--speed-time', '180',
                                 '--max-filesize', str(limit), '--dump-header', str(head),
                                 '--output', str(partial), '--write-out', '%{http_version} %{http_code}',
                                 '--user-agent', module.USER_AGENT, '-H', 'Accept-Encoding: gzip',
                                 '-H', 'Accept: text/csv', '--', release['bulk_csv']],
                                capture_output=True, text=True, check=False)
        raw = head.read_bytes() if head.exists() else b''
        fields = result.stdout.split()
        if len(fields) == 2 and fields[1].isdigit():
            receipt['http_status'] = int(fields[1])
        last = raw.strip().replace(b'\r\n', b'\n').split(b'\n\n')[-1]
        headers = BytesParser().parsebytes(last.partition(b'\n')[2])
        receipt['headers'] = {k: headers[k] for k in module.RECEIPT_HEADERS if k in headers}
        receipt['bytes'] = partial.stat().st_size if partial.exists() else 0
        if result.returncode:
            raise RuntimeError(f'FCC curl exit {result.returncode}, HTTP {receipt.get("http_status")}: {result.stderr.strip()}')
        _, encoding = check_response(result.stdout, raw, receipt['bytes'], limit)
        name = release['id'] + ('.csv.gz' if encoding == 'gzip' else '.csv')
        checksum = module.hash_file(partial)
        partial.rename(target / name)
        receipt.update(status='downloaded_unverified', content_encoding=encoding, file_name=name,
                       sha256_of_saved_payload_bytes=checksum)
    except (ValueError, OSError, RuntimeError) as error:
        receipt.update(status='failed', error=str(error))
        raise
    finally:
        receipt['ended_utc'] = module.utc_now()
        module.write_json(receipt_path, receipt)
        if receipt['status'] == 'failed':
            adapter.save_fcc_cooldown(cooldown_path, receipt)
    return target / name, receipt


def main():
    adapter_path = sys.argv.pop(1)
    spec = importlib.util.spec_from_file_location('fcc_native_adapter', adapter_path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    original_download = adapter.download_fcc
    # Only this process uses the replacement. Keep original receipt adoption.
    class Native:
        download_fcc = staticmethod(original_download)

        def __getattr__(self, name):
            return getattr(adapter, name)

    native = Native()
    adapter.download_fcc = lambda *args: download(native, *args)
    if sys.argv[1:2] != ['fcc']:
        raise ValueError('This wrapper is FCC-only')
    adapter.main()


if __name__ == '__main__':
    main()
