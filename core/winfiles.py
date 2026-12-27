"""Native handles for local NTFS workspaces. Never follow a final reparse point."""
import ctypes as c
from ctypes import wintypes as w
import msvcrt
import os
from .document import Fault

_kernel = c.WinDLL("kernel32", use_last_error=True)
_open = _kernel.CreateFileW
_open.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
_open.restype = w.HANDLE
_info = _kernel.GetFileInformationByHandleEx
_info.argtypes = (w.HANDLE, c.c_int, w.LPVOID, w.DWORD)
_info.restype = w.BOOL
_close = _kernel.CloseHandle
_close.argtypes = (w.HANDLE,)
_close.restype = w.BOOL


def open_regular(path, *, lock=False):
    # OPEN_REPARSE_POINT. Readers allow rename during an atomic replacement.
    # The stable lock allows other openers, but no deletion while in use.
    handle = _open(str(path), 0xc0000000 if lock else 0x80000000,
                   3 if lock else 7, None, 4 if lock else 3, 0x00200000, None)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        tag = (w.DWORD * 2)()  # FileAttributeTagInfo
        if not _info(handle, 9, tag, c.sizeof(tag)):
            raise c.WinError(c.get_last_error())
        if tag[0] & (0x400 | 0x10):
            raise Fault("Expected a regular file without a symlink or reparse point", field="path")
        return msvcrt.open_osfhandle(handle, os.O_BINARY | (os.O_RDWR if lock else os.O_RDONLY))
    except BaseException:
        _close(handle)
        raise


_set = _kernel.SetFileInformationByHandle
_set.argtypes = (w.HANDLE, c.c_int, w.LPVOID, w.DWORD)
_set.restype = w.BOOL


def replace(source, destination):
    """Rename the staged file even when another Lattice reader holds the old one."""
    name = str(destination.absolute()).encode("utf-16-le")

    # FileNameLength excludes the trailing wide NUL. Make room for it
    # explicitly, independent of structure alignment and path length.
    class Rename(c.Structure):
        _fields_ = [("flags", w.DWORD), ("root", w.HANDLE),
                    ("length", w.DWORD), ("name", c.c_char * (len(name) + 2))]

    # FileRenameInfoEx with REPLACE_IF_EXISTS | POSIX_SEMANTICS on local NTFS.
    info = Rename(3, None, len(name))
    c.memmove(c.addressof(info) + Rename.name.offset, name, len(name))
    handle = _open(str(source), 0x10000, 7, None, 3, 0x00200000, None)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        if not _set(handle, 22, c.byref(info), c.sizeof(info)):
            raise c.WinError(c.get_last_error())
    finally:
        _close(handle)
