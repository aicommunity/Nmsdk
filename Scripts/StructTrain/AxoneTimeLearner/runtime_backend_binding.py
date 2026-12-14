"""The exact Windows runtime/backend coupling, without creating any process.

Use before a Native claim as well as when constructing a runtime projection.
The frozen backend remains authoritative; this does not replace its checks.
"""


def check_windows_backend(manifest, backend):
    if not (manifest.get('windows_backend') == backend and
            manifest['build_flags'].get('windows_backend_sha256') == backend['sha256']):
        raise ValueError('windows_backend_changed')
    return backend
