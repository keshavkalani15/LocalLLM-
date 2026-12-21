"""Read-only local hardware discovery. No identifiers or telemetry leave the PC."""
import csv
import ctypes
import os
import platform
from pathlib import Path
import shutil
import subprocess

GIB = 1024 ** 3

def memory():
    if os.name == 'nt':
        class Status(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ('total', 'available', 'page_total', 'page_free', 'virtual_total', 'virtual_free', 'extended')]
        value = Status()
        value.length = ctypes.sizeof(value)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
            return value.total, value.available
    elif Path('/proc/meminfo').exists():
        fields = {line.split(':')[0]: int(line.split()[1]) * 1024 for line in Path('/proc/meminfo').read_text().splitlines() if len(line.split()) >= 2}
        return fields.get('MemTotal'), fields.get('MemAvailable')
    return None, None

def cpu_name():
    if os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                return winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine() or 'Not detected'

def gpus():
    binary = shutil.which('nvidia-smi')
    if binary:
        try:
            output = subprocess.run([binary, '--query-gpu=name,memory.total,memory.free', '--format=csv,noheader,nounits'],
                capture_output=True, text=True, timeout=4, check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            rows = list(csv.reader(output.stdout.splitlines()))
            return [{'name': r[0].strip(), 'vram_gb': round(float(r[1]) / 1024, 1),
                     'free_vram_gb': round(float(r[2]) / 1024, 1), 'source': 'nvidia-smi', 'acceleration_verified': False}
                    for r in rows if len(r) >= 3]
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    if os.name == 'nt':
        try:
            import winreg
            result = []
            path = r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    sub = winreg.EnumKey(root, index)
                    if not sub.isdigit():
                        continue
                    try:
                        with winreg.OpenKey(root, sub) as key:
                            name = winreg.QueryValueEx(key, 'DriverDesc')[0]
                            # Integrated/shared adapters are intentionally not assigned VRAM guesses.
                            result.append({'name': name, 'vram_gb': None, 'free_vram_gb': None,
                                           'source': 'Windows display driver', 'acceleration_verified': False})
                    except OSError:
                        continue
            return result
        except OSError:
            pass
    return []

def inspect_hardware(data_dir):
    warnings = []
    try:
        total, available = memory()
    except (OSError, AttributeError, ValueError):
        total, available = None, None
    if total is None:
        warnings.append('RAM could not be detected. Model recommendations need a manual hardware check.')
    try:
        free_disk = round(shutil.disk_usage(data_dir).free / GIB, 1)
    except OSError:
        free_disk = None
    adapters = gpus()
    if not adapters:
        warnings.append('GPU details were not detected; CPU estimates are used. This does not prove no GPU is present.')
    return {'os': platform.system() + ' ' + platform.release(), 'cpu': cpu_name(), 'logical_cores': os.cpu_count(),
            'ram_total_gb': round(total / GIB, 1) if total is not None else None,
            'ram_available_gb': round(available / GIB, 1) if available is not None else None,
            'disk_free_gb': free_disk, 'disk_scope': 'Application drive; custom Ollama storage can be on a different drive.',
            'gpus': adapters, 'warnings': warnings}
