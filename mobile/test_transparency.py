from unittest import TestCase

from mobile import theme


class ReducedTransparencyTests(TestCase):
    def setUp(self):
        self.addCleanup(theme.set_reduce_transparency, theme.reduce_transparency)
        self.addCleanup(theme.set_mode, theme.mode)

    def test_opacity_can_be_restored_without_changing_theme(self):
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                theme.set_mode(mode)
                theme.set_reduce_transparency(True)
                self.assertEqual(theme.panel_opacity(.76), 1)
                theme.set_reduce_transparency(False)
                self.assertEqual(theme.panel_opacity(.76), .76)
                self.assertEqual(theme.mode, mode)
