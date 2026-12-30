import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import preflight


class PreflightTest(unittest.TestCase):
    def _layout(self, with_dll):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        exe = root / "vodka-avx1.exe"
        exe.write_bytes(b"MZ")
        if with_dll:
            (root / "D3D12").mkdir()
            (root / "D3D12" / "D3D12Core.dll").write_bytes(b"MZ")
        self.addCleanup(tmp.cleanup)
        return root, exe

    def test_missing_dll_is_failure(self):
        root, _ = self._layout(with_dll=False)
        lines, fails = preflight.run_checks(roots=[root], ram_gb=20, avx2=False)
        self.assertEqual(fails, 1)
        self.assertTrue(any("[FALHA]" in l and "D3D12Core.dll" in l for l in lines))

    def test_present_dll_passes(self):
        root, _ = self._layout(with_dll=True)
        lines, fails = preflight.run_checks(roots=[root], ram_gb=32, avx2=True)
        self.assertEqual(fails, 0)
        self.assertTrue(any("D3D12Core.dll presente" in l for l in lines))

    def test_low_ram_and_no_avx2_are_warnings_not_failures(self):
        root, _ = self._layout(with_dll=True)
        lines, fails = preflight.run_checks(roots=[root], ram_gb=20, avx2=False)
        self.assertEqual(fails, 0)
        self.assertTrue(any("[AVISO] RAM" in l for l in lines))
        self.assertTrue(any("SEM AVX2" in l for l in lines))

    def test_polaris_blocker_warning(self):
        root, _ = self._layout(with_dll=True)
        lines, _ = preflight.run_checks(roots=[root], ram_gb=32, avx2=True)
        self.assertTrue(any("enhanced barriers" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
