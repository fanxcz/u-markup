"""Compiler smoke tests — built-in unittest, no dependencies."""

import unittest
from u_parser import UError, compile_u


class TestCompiler(unittest.TestCase):
    def test_nodes(self):
        ast = compile_u('@app [title: "Demo", theme: cyber-neon]\n  @hero\n    # Hello **U**\n    @button [primary] "Go" -> #somewhere\n')
        app = ast['children'][0]
        self.assertEqual(app['attrs']['theme'], 'cyber-neon')
        self.assertEqual(app['children'][0]['children'][1]['href'], '#somewhere')

    def test_bad_indent(self):
        with self.assertRaisesRegex(UError, 'indentation'):
            compile_u('@app\n   @card')

    def test_unknown_directive(self):
        with self.assertRaisesRegex(UError, 'unknown directive'):
            compile_u('@app\n  @nonexistent')

    def test_duplicate_ids(self):
        with self.assertRaisesRegex(UError, 'duplicate'):
            compile_u('@app\n  @section [id: "same"]\n  @section [id: "same"]')

    def test_invalid_url(self):
        with self.assertRaisesRegex(UError, 'unsupported button URL'):
            compile_u('@app\n  @button [glass] "Bad" -> javascript:alert(1)')

    def test_leaf_nesting(self):
        with self.assertRaisesRegex(UError, 'indentation'):
            compile_u('@app\n  # Heading\n    Nested')


if __name__ == '__main__':
    unittest.main()
