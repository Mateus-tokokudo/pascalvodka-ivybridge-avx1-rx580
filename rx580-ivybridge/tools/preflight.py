#!/usr/bin/env python3
"""Preflight RX 580 + Ivy Bridge para o overlay PascalVODKA.

Nao executa o jogo nem a camada. Checa RAM, AVX2, o executavel e a
D3D12Core.dll do Agility SDK (ausente = FALHA, exit nonzero) e avisa o
bloqueio Polaris/enhanced barriers. Hardware abaixo do recomendado e
AVISO, nao falha: quem decide testar mesmo assim e o usuario.
"""
import argparse
import os
import platform
import sys
from pathlib import Path

EXE_NAMES = ("vodka-avx1.exe", "vodka.exe", "pascalvodka.exe")


def total_ram_gb():
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1e9
    except (ValueError, OSError, AttributeError):
        pass
    try:  # Windows
        import ctypes

        class MemStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        st = MemStatus()
        st.dwLength = ctypes.sizeof(st)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return st.ullTotalPhys / 1e9
    except Exception:
        return None


def cpu_has_avx2():
    if platform.system() == "Windows":
        try:
            import ctypes
            # PF_AVX2_INSTRUCTIONS_AVAILABLE = 40
            return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40))
        except Exception:
            return None
    try:
        flags = Path("/proc/cpuinfo").read_text(errors="ignore")
        return " avx2 " in flags or "avx2\n" in flags
    except OSError:
        return None


def find_exe(explicit=None, roots=None):
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    here = Path(__file__).resolve()
    candidates = []
    for root in roots or []:
        candidates.append(Path(root))
    # layout do pacote extraido: exe na raiz (2 niveis acima de tools/),
    # pasta atual e pasta do script
    candidates += [here.parents[2], Path.cwd(), here.parent]
    for root in candidates:
        for name in EXE_NAMES:
            p = root / name
            if p.is_file():
                return p
    return None


def run_checks(exe=None, roots=None, ram_gb=None, avx2=None, gpu="rx580"):
    """Retorna (linhas, n_falhas)."""
    lines, fails = [], 0
    ram = total_ram_gb() if ram_gb is None else ram_gb
    if ram is None:
        lines.append("[AVISO] RAM: nao consegui detectar")
    elif ram < 32:
        lines.append(f"[AVISO] RAM {ram:.0f} GB abaixo dos 32 GB recomendados; "
                     "pagefile grande em SSD mitiga, nao resolve")
    else:
        lines.append(f"[OK] RAM {ram:.0f} GB")
    has_avx2 = cpu_has_avx2() if avx2 is None else avx2
    if has_avx2 is None:
        lines.append("[AVISO] AVX2: nao consegui detectar")
    elif has_avx2:
        lines.append("[OK] CPU com AVX2")
    else:
        lines.append("[AVISO] CPU SEM AVX2 (Ivy Bridge): use o build AVX1 + tradutor "
                     "AOT deste overlay; build comum crasha com instrucao ilegal")
    exe_path = find_exe(exe, roots)
    if exe_path is None:
        lines.append("[AVISO] executavel nao localizado (vodka-avx1.exe/vodka.exe); "
                     "passe --exe para checar a D3D12Core.dll")
    else:
        lines.append(f"[OK] executavel: {exe_path}")
        dll = exe_path.parent / "D3D12" / "D3D12Core.dll"
        if dll.is_file():
            lines.append(f"[OK] D3D12Core.dll presente: {dll}")
        else:
            fails += 1
            lines.append(f"[FALHA] D3D12Core.dll ausente: esperado em {dll}. "
                         "Sem ela (Agility SDK) o host nao cria device D3D12 e "
                         "crasha com 0x887E0003. Coloque a DLL na pasta D3D12 "
                         "ao lado do executavel.")
    if gpu and "580" in gpu:
        lines.append("[AVISO] RX 580 (Polaris, FL12_0) nao expoe enhanced barriers, "
                     "mesh shaders nem SV_Barycentrics nativo: o PascalVODKA "
                     "upstream exige enhanced barriers e nao abre nessa GPU. "
                     "Caminho viavel hoje: victory-rx580-noavx2.")
    lines.append(f"RESULTADO: {fails} falha(s)")
    return lines, fails


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exe", help="caminho do executavel (override)")
    ap.add_argument("--root", action="append", default=[],
                    help="pasta extra para procurar o executavel")
    ap.add_argument("--gpu", default="rx580")
    args = ap.parse_args(argv)
    lines, fails = run_checks(exe=args.exe, roots=args.root, gpu=args.gpu)
    print("\n".join(lines))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
