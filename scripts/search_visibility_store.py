"""Windows CurrentUser DPAPI store candidate, no plaintext files or network.

Only a pre-provisioned, trusted local directory and one writer are supported.
No ACL provisioning, concurrent-writer locking or protection against same-user
malware. Do not call with real data until the owner approves the local runtime.
"""
import ctypes
import json
import os
from pathlib import Path
import stat
import tempfile

from search_visibility_report import PROVIDERS
from search_visibility_api import _pairs, _bad_constant

_MAX_PLAIN = 1024 * 1024
_MAX_CIPHER = 2 * _MAX_PLAIN
_SCOPES = {"google": "https://www.googleapis.com/auth/webmasters.readonly",
           "bing": "Webmaster.read"}


class StoreFailure(RuntimeError):
    """Fixed diagnostic codes; do not print protected data or paths."""


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.c_void_p)]


def _dpapi(data, entropy, encrypt):
    if os.name != "nt":
        raise StoreFailure("WINDOWS_REQUIRED")
    limit = _MAX_PLAIN if encrypt else _MAX_CIPHER
    if type(data) is not bytes or not 0 < len(data) <= limit:
        raise StoreFailure("INVALID_STORE_SIZE")
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    fn = crypt.CryptProtectData if encrypt else crypt.CryptUnprotectData
    fn.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p,
                   ctypes.POINTER(_Blob), ctypes.c_void_p,
                   ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(_Blob)]
    fn.restype = ctypes.c_int
    source = ctypes.create_string_buffer(data, len(data))
    salt = ctypes.create_string_buffer(entropy, len(entropy))
    incoming = _Blob(len(data), ctypes.addressof(source))
    extra = _Blob(len(entropy), ctypes.addressof(salt))
    outgoing = _Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN only; never LOCAL_MACHINE.
        if not fn(ctypes.byref(incoming), None, ctypes.byref(extra),
                  None, None, 1, ctypes.byref(outgoing)):
            raise StoreFailure("DPAPI_FAILED")
        cap = _MAX_CIPHER if encrypt else _MAX_PLAIN
        if not outgoing.pbData or not 0 < outgoing.cbData <= cap:
            raise StoreFailure("INVALID_STORE_SIZE")
        return ctypes.string_at(outgoing.pbData, outgoing.cbData)
    finally:
        ctypes.memset(source, 0, len(source))
        if outgoing.pbData:
            if outgoing.cbData <= _MAX_CIPHER:
                ctypes.memset(outgoing.pbData, 0, outgoing.cbData)
            kernel.LocalFree(outgoing.pbData)


def _set_current_owner(path):
    """NTFS default owner may be the token's group; pin new files to user SID."""
    if os.name != "nt":
        return
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.restype = ctypes.c_int
    adv.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                     ctypes.POINTER(ctypes.c_void_p)]
    adv.OpenProcessToken.restype = ctypes.c_int
    adv.GetTokenInformation.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                        ctypes.c_void_p, ctypes.c_uint32,
                                        ctypes.POINTER(ctypes.c_uint32)]
    adv.GetTokenInformation.restype = ctypes.c_int
    adv.SetNamedSecurityInfoW.argtypes = [ctypes.c_wchar_p, ctypes.c_int,
                                         ctypes.c_uint32, ctypes.c_void_p,
                                         ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    adv.SetNamedSecurityInfoW.restype = ctypes.c_uint32
    handle = ctypes.c_void_p()
    if not adv.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(handle)):
        raise StoreFailure("STORE_OWNER_FAILED")
    try:
        size = ctypes.c_uint32()
        adv.GetTokenInformation(handle, 1, None, 0, ctypes.byref(size))
        if not ctypes.sizeof(ctypes.c_void_p) <= size.value <= 65536:
            raise StoreFailure("STORE_OWNER_FAILED")
        data = ctypes.create_string_buffer(size.value)
        if not adv.GetTokenInformation(handle, 1, data, size.value, ctypes.byref(size)):
            raise StoreFailure("STORE_OWNER_FAILED")
        sid = ctypes.cast(data, ctypes.POINTER(ctypes.c_void_p))[0]
        if not sid or adv.SetNamedSecurityInfoW(str(path), 1, 1, sid, None, None, None):
            raise StoreFailure("STORE_OWNER_FAILED")
    finally:
        kernel.CloseHandle(handle)


def _entry(path, directory=False, missing_ok=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if missing_ok:
            return None
        raise StoreFailure("STORE_NOT_PROVISIONED") from None
    except OSError:
        raise StoreFailure("STORE_IO_FAILED") from None
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & 0x400):
        raise StoreFailure("UNSAFE_STORE_PATH")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise StoreFailure("UNSAFE_STORE_PATH")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise StoreFailure("UNSAFE_STORE_PATH")
    return info


def _tree(root):
    if not root.is_absolute():
        raise StoreFailure("UNSAFE_STORE_PATH")
    for path in (*reversed(root.parents), root):
        _entry(path, directory=True)
        if os.path.lexists(path / ".git"):
            raise StoreFailure("STORE_INSIDE_GIT")


def _identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _validate(provider, kind, value):
    if provider not in PROVIDERS or kind not in ("credentials", "report", "guard"):
        raise StoreFailure("INVALID_STORE_SLOT")
    if type(value) is not dict or value.get("provider") != provider:
        raise StoreFailure("INVALID_STORE_RECORD")
    if kind == "guard":
        if set(value) != {"provider", "state"} or value.get("state") not in ("READY", "PENDING", "BLOCKED"):
            raise StoreFailure("INVALID_STORE_RECORD")
        return
    if kind == "report":
        if (type(value.get("schema")) is not int or value["schema"] != 1
                or value.get("site") != PROVIDERS[provider]):
            raise StoreFailure("INVALID_STORE_RECORD")
        # Trusted output of collect_provider only, not a general report parser.
        return
    if (set(value) != {"provider", "scope", "client_id", "client_secret", "refresh_token"}
            or value.get("scope") != _SCOPES[provider]):
        raise StoreFailure("INVALID_STORE_RECORD")
    for key in ("client_id", "client_secret", "refresh_token"):
        item = value[key]
        # Public OAuth clients may have no client secret.
        if (type(item) is not str or len(item) > 16384
                or (key != "client_secret" and not item)
                or any(ord(char) < 33 or ord(char) > 126 for char in item)):
            raise StoreFailure("INVALID_STORE_RECORD")


class _Store:
    """Internal, trusted path; public constructor fixes LOCALAPPDATA location."""

    def __init__(self, root):
        self._root = root
        _tree(root)

    def _slot(self, provider, kind):
        if provider not in PROVIDERS or kind not in ("credentials", "report", "guard"):
            raise StoreFailure("INVALID_STORE_SLOT")
        folder = self._root / ("reports" if kind == "report" else "credentials")
        _tree(folder)
        name = provider + (".refresh.dpapi" if kind == "guard" else ".dpapi")
        entropy = ("TalonSQU/SearchVisibility/v1/" + kind + "/" + provider).encode("ascii")
        return folder / name, entropy

    def save(self, provider, kind, value):
        _validate(provider, kind, value)
        path, entropy = self._slot(provider, kind)
        old = _entry(path, missing_ok=True)
        try:
            plain = json.dumps(value, ensure_ascii=True, allow_nan=False,
                               separators=(",", ":"), sort_keys=True).encode("ascii")
        except (ValueError, TypeError, RecursionError):
            raise StoreFailure("INVALID_STORE_RECORD") from None
        if not 0 < len(plain) <= _MAX_PLAIN:
            raise StoreFailure("INVALID_STORE_SIZE")
        cipher = _dpapi(plain, entropy, True)
        if type(cipher) is not bytes or not 0 < len(cipher) <= _MAX_CIPHER:
            raise StoreFailure("INVALID_STORE_SIZE")
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".encrypted-",
                                             delete=False) as stream:
                temp = Path(stream.name)
                stream.write(cipher)
                stream.flush()
                os.fsync(stream.fileno())
            _set_current_owner(temp)
            _tree(path.parent)
            current = _entry(path, missing_ok=True)
            if ((old is None) != (current is None)
                    or old is not None and _identity(old) != _identity(current)):
                raise StoreFailure("STORE_CHANGED")
            os.replace(temp, path)
            temp = None
        except OSError:
            raise StoreFailure("STORE_IO_FAILED") from None
        finally:
            if temp is not None:
                try:
                    temp.unlink(missing_ok=True)
                except OSError:
                    pass

    def load(self, provider, kind):
        path, entropy = self._slot(provider, kind)
        before = _entry(path, missing_ok=True)
        if before is None:
            return None
        if not 0 < before.st_size <= _MAX_CIPHER:
            raise StoreFailure("INVALID_STORE_SIZE")
        try:
            with path.open("rb") as stream:
                if _identity(os.fstat(stream.fileno())) != _identity(before):
                    raise StoreFailure("STORE_CHANGED")
                cipher = stream.read(_MAX_CIPHER + 1)
                if _identity(os.fstat(stream.fileno())) != _identity(before):
                    raise StoreFailure("STORE_CHANGED")
        except OSError:
            raise StoreFailure("STORE_IO_FAILED") from None
        if _identity(_entry(path)) != _identity(before):
            raise StoreFailure("STORE_CHANGED")
        if not 0 < len(cipher) <= _MAX_CIPHER:
            raise StoreFailure("INVALID_STORE_SIZE")
        plain = _dpapi(cipher, entropy, False)
        if type(plain) is not bytes or not 0 < len(plain) <= _MAX_PLAIN:
            raise StoreFailure("INVALID_STORE_SIZE")
        try:
            result = json.loads(plain.decode("ascii"), object_pairs_hook=_pairs,
                                parse_constant=_bad_constant)
        except (ValueError, RecursionError):
            raise StoreFailure("INVALID_STORE_RECORD") from None
        _validate(provider, kind, result)
        return result


def open_store(*, enabled=False):
    """No directory creation or permission changes; owner provisions first."""
    if enabled is not True:
        raise StoreFailure("STORE_NOT_ENABLED")
    if os.name != "nt":
        raise StoreFailure("WINDOWS_REQUIRED")
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        raise StoreFailure("PUBLIC_CI_FORBIDDEN")
    raw = os.environ.get("LOCALAPPDATA", "")
    base = Path(raw)
    if (not base.is_absolute() or len(base.drive) != 2 or base.drive[1] != ":"
            or any(part in (".", "..") or ":" in part for part in base.parts[1:])):
        raise StoreFailure("UNSAFE_STORE_PATH")
    root = base / "TalonSQU" / "SearchVisibility"
    store = _Store(root)
    for folder in ("credentials", "reports"):
        _tree(root / folder)
    return store
