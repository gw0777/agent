import tempfile
import unittest
from pathlib import Path

import fix_terms as f

NAMES, PAIRS = f.load()


class TestFixTerms(unittest.TestCase):
    def test_every_name_survives_spacing(self):
        for n in NAMES:
            spaced = " ".join(n.replace(" ", ""))
            self.assertEqual(f.fix(spaced, NAMES)[0], n)
            self.assertEqual(f.fix(n, NAMES), (n, []))

    def test_spoken_letters(self):
        self.assertEqual(f.fix("에이아이 기반 시니어 트레이닝과 근기능 관리", NAMES)[0], "AI기반시니어트레이닝과근기능관리")
        self.assertEqual(f.fix("이엠지 기반 운동기능 평가 처방론", NAMES)[0], "EMG기반운동기능평가처방론")

    def test_does_not_join_lines_or_touch_other_text(self):
        for t in ("스포츠\n경영론", "특수체육 수업 관찰 일지", ""):
            self.assertEqual(f.fix(t, NAMES), (t, []))

    def test_misspelling_is_only_suggested(self):
        t = "재활 운동 처방논은 다음에 봅니다"
        self.assertEqual(f.fix(t, NAMES)[0], t)
        self.assertEqual(f.suggest(t, NAMES), [("재활 운동 처방논", "재활운동처방론")])

    def test_numbers(self):
        self.assertEqual(f.check_numbers("31과목 83학점, 17과목 48학점, 6과목 17학점", PAIRS), [])
        self.assertEqual(f.check_numbers("31과목 84학점", PAIRS), ["31과목 84학점"])

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d, "a.txt"), Path(d, "b.txt")
            src.write_text("스포츠 산업론", encoding="utf-8")
            out.write_text("원본", encoding="utf-8")
            with self.assertRaises(SystemExit):
                f.main([str(src), "-o", str(out)])
            self.assertEqual(out.read_text(encoding="utf-8"), "원본")


if __name__ == "__main__":
    unittest.main()
